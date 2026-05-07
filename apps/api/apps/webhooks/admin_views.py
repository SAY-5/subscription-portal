"""Admin endpoints for inspecting + replaying DLQ rows.

Auth: requires the request user to have ``is_staff=True`` (the existing
JWT auth stack populates ``request.user`` from the bearer token). Tenants
can NOT see other tenants' DLQ rows even if they were granted staff —
the queryset is always scoped to ``request.user.webhook_endpoints``.

Pagination uses cursor pagination keyed on ``-created_at, id`` so admin
clients can page through huge DLQ backlogs without skipping rows.
"""
from __future__ import annotations

from rest_framework import generics, permissions, status
from rest_framework.exceptions import NotFound
from rest_framework.pagination import CursorPagination
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import DeliveryStatus, WebhookDelivery
from .serializers import WebhookDeliverySerializer


class _IsStaff(permissions.BasePermission):
    def has_permission(self, request, view) -> bool:
        return bool(request.user and request.user.is_authenticated and request.user.is_staff)


class _DLQCursorPagination(CursorPagination):
    ordering = "-created_at"
    page_size = 20
    cursor_query_param = "cursor"


class WebhookDLQListView(generics.ListAPIView):
    serializer_class = WebhookDeliverySerializer
    permission_classes = [_IsStaff]
    pagination_class = _DLQCursorPagination

    def get_queryset(self):
        # Scope strictly to the staff member's own endpoints — no cross-tenant peek.
        return WebhookDelivery.objects.filter(
            status=DeliveryStatus.DLQ,
            endpoint__tenant=self.request.user,
        ).order_by("-created_at", "-id")


class WebhookDLQReplayView(APIView):
    permission_classes = [_IsStaff]

    def post(self, request, pk: int) -> Response:
        try:
            delivery = WebhookDelivery.objects.get(
                pk=pk,
                status=DeliveryStatus.DLQ,
                endpoint__tenant=request.user,
            )
        except WebhookDelivery.DoesNotExist as exc:
            raise NotFound("DLQ delivery not found") from exc
        # Reset attempt counter and re-queue with scheduled_for=now so the
        # next worker tick picks it up.
        from django.utils import timezone

        delivery.attempt_count = 0
        delivery.status = DeliveryStatus.PENDING
        delivery.scheduled_for = timezone.now()
        delivery.last_error = ""
        delivery.save(
            update_fields=[
                "attempt_count",
                "status",
                "scheduled_for",
                "last_error",
            ]
        )
        return Response(
            WebhookDeliverySerializer(delivery).data,
            status=status.HTTP_200_OK,
        )
