"""Plan + subscription views."""
from __future__ import annotations

from rest_framework.exceptions import NotFound
from rest_framework.generics import RetrieveAPIView

from .models import Subscription, SubscriptionStatus
from .serializers import SubscriptionSerializer


class CurrentPlanView(RetrieveAPIView):
    serializer_class = SubscriptionSerializer

    def get_object(self) -> Subscription:
        sub = (
            Subscription.objects.select_related("plan")
            .filter(
                user=self.request.user,
                status__in=[SubscriptionStatus.ACTIVE, SubscriptionStatus.PAST_DUE],
            )
            .order_by("-created_at")
            .first()
        )
        if not sub:
            raise NotFound("No active subscription")
        return sub
