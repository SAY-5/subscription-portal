"""Serializers for plans + subscriptions."""
from __future__ import annotations

from rest_framework import serializers

from .models import Plan, Subscription


class PlanSerializer(serializers.ModelSerializer):
    price = serializers.SerializerMethodField()

    class Meta:
        model = Plan
        fields = ("id", "name", "tier", "price_cents", "price", "billing_cycle", "features")
        read_only_fields = fields

    def get_price(self, obj: Plan) -> str:
        return f"{obj.price_cents / 100:.2f}"


class SubscriptionSerializer(serializers.ModelSerializer):
    plan = PlanSerializer(read_only=True)

    class Meta:
        model = Subscription
        fields = (
            "id",
            "plan",
            "status",
            "started_at",
            "current_period_end",
            "cancel_at_period_end",
        )
        read_only_fields = fields
