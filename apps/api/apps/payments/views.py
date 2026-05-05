"""Payment method endpoints."""
from __future__ import annotations

from django.db import transaction
from rest_framework import generics, status
from rest_framework.exceptions import NotFound
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import PaymentMethod
from .providers.loader import get_payment_provider
from .serializers import PaymentMethodCreateSerializer, PaymentMethodSerializer


class PaymentMethodListCreate(generics.ListCreateAPIView):
    serializer_class = PaymentMethodSerializer
    pagination_class = None

    def get_queryset(self):
        return PaymentMethod.objects.filter(user=self.request.user)

    def create(self, request: Request, *args, **kwargs) -> Response:
        ser = PaymentMethodCreateSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        provider = get_payment_provider()
        details = provider.tokenize(ser.validated_data["provider_token"])

        with transaction.atomic():
            existing = PaymentMethod.objects.filter(
                user=request.user, provider_token=details.provider_token
            ).first()
            if existing is not None:
                pm = existing
            else:
                is_default = not PaymentMethod.objects.filter(user=request.user).exists()
                pm = PaymentMethod.objects.create(
                    user=request.user,
                    provider="fake",
                    provider_token=details.provider_token,
                    brand=details.brand,
                    last4=details.last4,
                    is_default=is_default,
                )
        return Response(
            PaymentMethodSerializer(pm).data,
            status=status.HTTP_201_CREATED,
        )


def _get_user_payment_method(request, pk: int) -> PaymentMethod:
    try:
        return PaymentMethod.objects.get(pk=pk, user=request.user)
    except PaymentMethod.DoesNotExist as exc:
        raise NotFound("Payment method not found") from exc


class PaymentMethodSetDefault(APIView):
    def post(self, request: Request, pk: int) -> Response:
        pm = _get_user_payment_method(request, pk)
        with transaction.atomic():
            PaymentMethod.objects.filter(user=request.user, is_default=True).update(
                is_default=False
            )
            pm.is_default = True
            pm.save(update_fields=["is_default"])
        return Response(PaymentMethodSerializer(pm).data, status=status.HTTP_200_OK)


class PaymentMethodDelete(APIView):
    def delete(self, request: Request, pk: int) -> Response:
        pm = _get_user_payment_method(request, pk)
        was_default = pm.is_default
        with transaction.atomic():
            pm.delete()
            if was_default:
                # Promote any remaining method to default for predictability.
                next_pm = (
                    PaymentMethod.objects.filter(user=request.user)
                    .order_by("-created_at")
                    .first()
                )
                if next_pm:
                    next_pm.is_default = True
                    next_pm.save(update_fields=["is_default"])
        return Response(status=status.HTTP_204_NO_CONTENT)
