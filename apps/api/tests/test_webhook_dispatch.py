"""Dispatch tests — domain events fan out to matching endpoints only."""
from __future__ import annotations

import pytest

from apps.orders.factories import OrderFactory
from apps.orders.models import OrderStatus
from apps.plans.factories import SubscriptionFactory
from apps.webhooks.factories import WebhookEndpointFactory
from apps.webhooks.models import DeliveryStatus, WebhookDelivery, WebhookEvent

pytestmark = pytest.mark.django_db


def test_skipping_an_order_creates_pending_delivery(auth_client, user):
    sub = SubscriptionFactory(user=user)
    order = OrderFactory(subscription=sub, status=OrderStatus.SCHEDULED)
    WebhookEndpointFactory(
        tenant=user,
        events_subscribed=[WebhookEvent.ORDER_SKIPPED],
    )

    r = auth_client.post(f"/api/me/orders/{order.id}/skip")
    assert r.status_code == 200, r.data

    deliveries = list(WebhookDelivery.objects.all())
    assert len(deliveries) == 1
    d = deliveries[0]
    assert d.status == DeliveryStatus.PENDING
    assert d.event_type == WebhookEvent.ORDER_SKIPPED
    assert d.payload["order_id"] == order.id
    assert d.payload["status"] == "skipped"


def test_rescheduling_creates_pending_delivery(auth_client, user):
    sub = SubscriptionFactory(user=user)
    order = OrderFactory(subscription=sub, status=OrderStatus.SCHEDULED)
    WebhookEndpointFactory(
        tenant=user,
        events_subscribed=[WebhookEvent.ORDER_RESCHEDULED],
    )
    from datetime import timedelta

    from django.utils import timezone

    new_date = (timezone.now() + timedelta(days=10)).isoformat()
    r = auth_client.post(
        f"/api/me/orders/{order.id}/reschedule",
        data={"scheduled_for": new_date},
        format="json",
    )
    assert r.status_code == 200, r.data

    deliveries = list(WebhookDelivery.objects.all())
    assert len(deliveries) == 1
    assert deliveries[0].event_type == WebhookEvent.ORDER_RESCHEDULED


def test_endpoint_not_subscribed_skipped(auth_client, user):
    sub = SubscriptionFactory(user=user)
    order = OrderFactory(subscription=sub, status=OrderStatus.SCHEDULED)
    # Endpoint is only listening for cancellations -> skip should not fan out.
    WebhookEndpointFactory(
        tenant=user,
        events_subscribed=[WebhookEvent.ORDER_CANCELLED],
    )
    r = auth_client.post(f"/api/me/orders/{order.id}/skip")
    assert r.status_code == 200
    assert WebhookDelivery.objects.count() == 0


def test_inactive_endpoint_skipped(auth_client, user):
    sub = SubscriptionFactory(user=user)
    order = OrderFactory(subscription=sub, status=OrderStatus.SCHEDULED)
    WebhookEndpointFactory(
        tenant=user,
        events_subscribed=[WebhookEvent.ORDER_SKIPPED],
        is_active=False,
    )
    r = auth_client.post(f"/api/me/orders/{order.id}/skip")
    assert r.status_code == 200
    assert WebhookDelivery.objects.count() == 0


def test_dispatch_does_not_leak_across_tenants(auth_client, user, other_user):
    sub = SubscriptionFactory(user=user)
    order = OrderFactory(subscription=sub, status=OrderStatus.SCHEDULED)
    # Other tenant's endpoint must not be hit.
    WebhookEndpointFactory(
        tenant=other_user,
        events_subscribed=[WebhookEvent.ORDER_SKIPPED],
    )
    r = auth_client.post(f"/api/me/orders/{order.id}/skip")
    assert r.status_code == 200
    assert WebhookDelivery.objects.count() == 0
