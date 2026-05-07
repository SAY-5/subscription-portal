"""Order endpoints — list, skip, reschedule, receipt."""
from __future__ import annotations

import time

from django.http import HttpResponse
from django.urls import reverse
from rest_framework import generics, status
from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError
from rest_framework.pagination import CursorPagination
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Order, OrderStatus
from .receipts import (
    render_receipt_pdf,
    sign_receipt_url,
    verify_receipt_signature,
)
from .serializers import OrderSerializer, RescheduleSerializer
from .state import is_transition_allowed

# Signed receipt URLs are valid for one hour.
RECEIPT_URL_TTL_SECONDS = 3600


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


class OrderReceiptUrlView(APIView):
    """Return a short-lived signed URL the client can follow to fetch the PDF."""

    def get(self, request: Request, pk: int) -> Response:
        order = _get_user_order(request, pk)
        expires_at = int(time.time()) + RECEIPT_URL_TTL_SECONDS
        signature = sign_receipt_url(order.id, expires_at)
        path = reverse("order-receipt-pdf", args=[order.id])
        url = request.build_absolute_uri(f"{path}?expires={expires_at}&sig={signature}")
        return Response(
            {"url": url, "expires_at": expires_at},
            status=status.HTTP_200_OK,
        )


class OrderReceiptPdfView(APIView):
    """Stream the PDF if the URL signature is valid and unexpired.

    No JWT — the signed URL itself is the proof of access. This is what
    lets clients pass the link to a download manager or preview pane that
    has no Authorization header support.
    """

    permission_classes = [AllowAny]
    authentication_classes: list = []

    def get(self, request: Request, pk: int) -> HttpResponse:
        try:
            expires_at = int(request.query_params.get("expires", "0"))
        except (TypeError, ValueError) as exc:
            raise PermissionDenied("invalid expires") from exc
        signature = request.query_params.get("sig", "")
        if not signature or expires_at <= 0:
            raise PermissionDenied("missing signature or expires")
        if expires_at < int(time.time()):
            raise PermissionDenied("link expired")
        if not verify_receipt_signature(pk, expires_at, signature):
            raise PermissionDenied("invalid signature")
        try:
            order = Order.objects.select_related("subscription__plan").get(pk=pk)
        except Order.DoesNotExist as exc:
            raise NotFound("order not found") from exc
        import hashlib

        pdf_bytes = render_receipt_pdf(order)
        return HttpResponse(
            pdf_bytes,
            content_type="application/pdf",
            headers={
                "Content-Disposition": f'attachment; filename="receipt-{order.id}.pdf"',
                "X-Receipt-SHA256": hashlib.sha256(pdf_bytes).hexdigest(),
            },
        )
