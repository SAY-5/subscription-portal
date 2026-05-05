"""Delivery factories."""
from __future__ import annotations

import factory

from apps.plans.factories import SubscriptionFactory

from .models import DeliveryFrequency, DeliveryPreference


class DeliveryPreferenceFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = DeliveryPreference
        django_get_or_create = ("subscription",)

    subscription = factory.SubFactory(SubscriptionFactory)
    frequency = DeliveryFrequency.MONTHLY
    preferred_dow = 0
    address = factory.LazyFunction(
        lambda: {
            "line1": "1 Test St",
            "line2": "",
            "city": "Springfield",
            "region": "IL",
            "postal_code": "62704",
            "country": "US",
        }
    )
