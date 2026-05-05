"""Factory_boy factories for plans."""
from __future__ import annotations

from datetime import timedelta

import factory
from django.utils import timezone

from apps.accounts.factories import UserFactory

from .models import BillingCycle, Plan, PlanTier, Subscription, SubscriptionStatus


class PlanFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Plan

    name = factory.Sequence(lambda n: f"Plan {n}")
    tier = PlanTier.STANDARD
    price_cents = 1999
    billing_cycle = BillingCycle.MONTHLY
    features = factory.LazyFunction(list)
    is_active = True


class SubscriptionFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Subscription

    user = factory.SubFactory(UserFactory)
    plan = factory.SubFactory(PlanFactory)
    status = SubscriptionStatus.ACTIVE
    started_at = factory.LazyFunction(timezone.now)
    current_period_end = factory.LazyFunction(lambda: timezone.now() + timedelta(days=30))
    cancel_at_period_end = False
