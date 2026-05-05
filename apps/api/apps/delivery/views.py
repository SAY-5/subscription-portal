"""Delivery preference endpoints."""
from __future__ import annotations

from rest_framework import generics
from rest_framework.exceptions import NotFound

from apps.plans.models import Subscription, SubscriptionStatus

from .models import DeliveryPreference
from .serializers import DeliveryPreferenceSerializer


class DeliveryPreferenceView(generics.RetrieveUpdateAPIView):
    serializer_class = DeliveryPreferenceSerializer
    http_method_names = ["get", "patch"]

    def get_object(self) -> DeliveryPreference:
        sub = (
            Subscription.objects.filter(
                user=self.request.user,
                status__in=[SubscriptionStatus.ACTIVE, SubscriptionStatus.PAST_DUE],
            )
            .order_by("-created_at")
            .first()
        )
        if not sub:
            raise NotFound("No active subscription")
        pref, _ = DeliveryPreference.objects.get_or_create(subscription=sub)
        return pref
