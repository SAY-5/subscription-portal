"""Order endpoints — list, skip, reschedule."""
from __future__ import annotations

from rest_framework import generics, status
from rest_framework.exceptions import NotFound, ValidationError
from rest_framework.pagination import CursorPagination
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Order, OrderStatus
from .serializers import OrderSerializer, RescheduleSerializer
from .state import is_transition_allowed


class OrderCursorPagination(CursorPagination):
    ordering = "scheduled_for"
    page_size = 20
    cursor_query_param = "cursor"


def _get_user_order(request, order_id: int) -> Order:
    qs = Order.objects.filter(subscription__user=request.user)
    try:
        return qs.get(pk=order_id)
    except Order.DoesNotExist as exc:
        raise NotFound("Order not found") from exc


class OrderListView(generics.ListAPIView):
    serializer_class = OrderSerializer
    pagination_class = OrderCursorPagination

    def get_queryset(self):
        return Order.objects.filter(subscription__user=self.request.user).order_by(
            "scheduled_for", "id"
        )


class OrderSkipView(APIView):
    def post(self, request: Request, pk: int) -> Response:
        order = _get_user_order(request, pk)
        if not is_transition_allowed(order.status, "skip"):
            raise ValidationError(
                f"Cannot skip an order in status '{order.status}'"
            )
        order.status = OrderStatus.SKIPPED
        order.save(update_fields=["status", "updated_at"])
        return Response(OrderSerializer(order).data, status=status.HTTP_200_OK)


class OrderRescheduleView(APIView):
    def post(self, request: Request, pk: int) -> Response:
        order = _get_user_order(request, pk)
        if not is_transition_allowed(order.status, "reschedule"):
            raise ValidationError(
                f"Cannot reschedule an order in status '{order.status}'"
            )
        ser = RescheduleSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        order.scheduled_for = ser.validated_data["scheduled_for"]
        order.save(update_fields=["scheduled_for", "updated_at"])
        # Reschedule keeps status=scheduled so signals don't fire — emit
        # the order.rescheduled event explicitly.
        from apps.webhooks.dispatch import dispatch as _dispatch_webhook
        from apps.webhooks.models import WebhookEvent

        _dispatch_webhook(
            WebhookEvent.ORDER_RESCHEDULED,
            order.subscription.user_id,
            {
                "order_id": order.pk,
                "subscription_id": order.subscription_id,
                "status": order.status,
                "scheduled_for": order.scheduled_for.isoformat(),
                "total_cents": order.total_cents,
            },
        )
        return Response(OrderSerializer(order).data, status=status.HTTP_200_OK)
