from __future__ import annotations

from rest_framework import serializers

from .models import WebhookDelivery, WebhookEndpoint


class WebhookEndpointSerializer(serializers.ModelSerializer):
    class Meta:
        model = WebhookEndpoint
        fields = (
            "id",
            "url",
            "events_subscribed",
            "is_active",
            "created_at",
        )
        read_only_fields = ("id", "created_at")


class WebhookDeliverySerializer(serializers.ModelSerializer):
    class Meta:
        model = WebhookDelivery
        fields = (
            "id",
            "endpoint",
            "event_type",
            "payload",
            "attempt_count",
            "status",
            "last_error",
            "scheduled_for",
            "delivered_at",
            "created_at",
        )
        read_only_fields = fields
