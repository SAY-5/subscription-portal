"""Smoke coverage for the webhook module.

Concrete property tests for HMAC signing live in ``test_webhook_signing.py``;
backoff schedule + DLQ tests live in ``test_webhook_delivery.py`` and
``test_webhook_admin.py``. This file just exercises the obvious paths so
the coverage floor passes the moment the module lands.
"""
from __future__ import annotations

import pytest

from apps.orders.factories import OrderFactory
from apps.orders.models import OrderStatus
from apps.plans.factories import SubscriptionFactory
from apps.webhooks.factories import WebhookEndpointFactory
from apps.webhooks.models import DeliveryStatus, WebhookDelivery, WebhookEvent

pytestmark = pytest.mark.django_db


def test_endpoint_str_and_secret_hash():
    ep = WebhookEndpointFactory(secret="hello")
    s = str(ep)
    assert "WebhookEndpoint" in s
    assert ep.secret_hash != ""
    assert len(ep.secret_hash) == 64


def test_delivery_str_and_creation():
    ep = WebhookEndpointFactory()
    d = WebhookDelivery.objects.create(
        endpoint=ep,
        event_type=WebhookEvent.ORDER_SKIPPED,
        payload={"x": 1},
        scheduled_for=ep.created_at,
    )
    s = str(d)
    assert "WebhookDelivery" in s
    assert d.status == DeliveryStatus.PENDING


def test_skip_dispatches_to_subscribed_endpoint(auth_client, user):
    sub = SubscriptionFactory(user=user)
    order = OrderFactory(subscription=sub, status=OrderStatus.SCHEDULED)
    WebhookEndpointFactory(
        tenant=user,
        events_subscribed=[WebhookEvent.ORDER_SKIPPED],
    )
    r = auth_client.post(f"/api/me/orders/{order.id}/skip")
    assert r.status_code == 200
    assert WebhookDelivery.objects.count() == 1


def test_signing_module_round_trip():
    from apps.webhooks.signing import (
        canonical_payload_bytes,
        sign_payload,
        verify_signature,
    )

    body = canonical_payload_bytes({"k": 1, "z": "x"})
    sig = sign_payload("s", body)
    assert verify_signature("s", body, sig) is True
    assert verify_signature("s", body, "bad") is False


def test_dispatch_with_user_id_resolves_user(user):
    from apps.webhooks.dispatch import dispatch

    WebhookEndpointFactory(
        tenant=user,
        events_subscribed=[WebhookEvent.ORDER_SKIPPED],
    )
    rows = dispatch(WebhookEvent.ORDER_SKIPPED, user.pk, {"x": 1})
    assert len(rows) == 1
    assert rows[0].endpoint.tenant == user
