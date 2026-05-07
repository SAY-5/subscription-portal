"""Factories for webhook endpoint + delivery records."""
from __future__ import annotations

import factory
from django.utils import timezone

from apps.accounts.factories import UserFactory

from .models import DeliveryStatus, WebhookDelivery, WebhookEndpoint, WebhookEvent


class WebhookEndpointFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = WebhookEndpoint

    tenant = factory.SubFactory(UserFactory)
    url = factory.Sequence(lambda n: f"https://example-{n}.test/hook")
    secret = "shh-secret"
    events_subscribed = factory.LazyFunction(
        lambda: [WebhookEvent.ORDER_SKIPPED, WebhookEvent.ORDER_RESCHEDULED]
    )
    is_active = True


class WebhookDeliveryFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = WebhookDelivery

    endpoint = factory.SubFactory(WebhookEndpointFactory)
    event_type = WebhookEvent.ORDER_SKIPPED
    payload = factory.LazyFunction(lambda: {"order_id": 1})
    status = DeliveryStatus.PENDING
    scheduled_for = factory.LazyFunction(timezone.now)
