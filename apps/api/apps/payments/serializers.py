"""Payment method serializers."""
from __future__ import annotations

from rest_framework import serializers

from .models import PaymentMethod


class PaymentMethodSerializer(serializers.ModelSerializer):
    class Meta:
        model = PaymentMethod
        fields = ("id", "provider", "brand", "last4", "is_default", "created_at")
        read_only_fields = fields


class PaymentMethodCreateSerializer(serializers.Serializer):
    provider_token = serializers.CharField(min_length=1, max_length=128)
