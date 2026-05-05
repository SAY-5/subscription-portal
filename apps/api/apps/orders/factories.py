"""Order factories."""
from __future__ import annotations

from datetime import timedelta

import factory
from django.utils import timezone

from apps.plans.factories import SubscriptionFactory

from .models import Order, OrderStatus


class OrderFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Order

    subscription = factory.SubFactory(SubscriptionFactory)
    status = OrderStatus.SCHEDULED
    scheduled_for = factory.LazyFunction(lambda: timezone.now() + timedelta(days=7))
    total_cents = 1999
