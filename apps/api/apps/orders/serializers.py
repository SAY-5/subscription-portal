"""Order serializers and request validation."""
from __future__ import annotations

from datetime import timedelta

from django.utils import timezone
from rest_framework import serializers

from .models import Order

# Customers must reschedule at least this far in advance.
MIN_RESCHEDULE_LEAD = timedelta(hours=24)


class OrderSerializer(serializers.ModelSerializer):
    class Meta:
        model = Order
        fields = ("id", "status", "scheduled_for", "total_cents")
        read_only_fields = fields


class RescheduleSerializer(serializers.Serializer):
    scheduled_for = serializers.DateTimeField()

    def validate_scheduled_for(self, value):
        now = timezone.now()
        if value <= now:
            raise serializers.ValidationError("scheduled_for must be in the future")
        if value < now + MIN_RESCHEDULE_LEAD:
            raise serializers.ValidationError(
                "scheduled_for must be at least 24 hours from now"
            )
        return value
