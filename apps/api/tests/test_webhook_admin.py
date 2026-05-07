"""Admin DLQ list + replay endpoint tests."""
from __future__ import annotations

from datetime import timedelta

import pytest
from django.utils import timezone

from apps.accounts.factories import UserFactory
from apps.webhooks.factories import WebhookDeliveryFactory, WebhookEndpointFactory
from apps.webhooks.models import DeliveryStatus

pytestmark = pytest.mark.django_db


def _staff_client(api_client):
    user = UserFactory(is_staff=True)
    from rest_framework_simplejwt.tokens import RefreshToken

    refresh = RefreshToken.for_user(user)
    api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {refresh.access_token}")
    return api_client, user


def test_dlq_list_requires_staff(api_client):
    # No auth at all.
    r = api_client.get("/api/admin/webhooks/dlq")
    assert r.status_code in (401, 403)
    # Authenticated but not staff.
    user = UserFactory(is_staff=False)
    from rest_framework_simplejwt.tokens import RefreshToken

    api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {RefreshToken.for_user(user).access_token}")
    r = api_client.get("/api/admin/webhooks/dlq")
    assert r.status_code == 403


def test_dlq_list_only_returns_own_tenant(api_client):
    client, staff = _staff_client(api_client)
    own_ep = WebhookEndpointFactory(tenant=staff)
    other_ep = WebhookEndpointFactory()
    WebhookDeliveryFactory(endpoint=own_ep, status=DeliveryStatus.DLQ)
    WebhookDeliveryFactory(endpoint=other_ep, status=DeliveryStatus.DLQ)
    # And a non-DLQ row that should be filtered out.
    WebhookDeliveryFactory(endpoint=own_ep, status=DeliveryStatus.PENDING)

    r = client.get("/api/admin/webhooks/dlq")
    assert r.status_code == 200
    assert len(r.data["results"]) == 1
    assert r.data["results"][0]["status"] == "dlq"


def test_dlq_replay_resets_state(api_client):
    client, staff = _staff_client(api_client)
    ep = WebhookEndpointFactory(tenant=staff)
    long_ago = timezone.now() - timedelta(days=1)
    d = WebhookDeliveryFactory(
        endpoint=ep,
        status=DeliveryStatus.DLQ,
        attempt_count=5,
        scheduled_for=long_ago,
        last_error="500: boom",
    )

    r = client.post(f"/api/admin/webhooks/dlq/{d.id}/replay")
    assert r.status_code == 200, r.data

    d.refresh_from_db()
    assert d.status == DeliveryStatus.PENDING
    assert d.attempt_count == 0
    assert d.last_error == ""
    # Re-scheduled to "now-ish" so the worker picks it up immediately.
    assert d.scheduled_for >= timezone.now() - timedelta(seconds=5)


def test_dlq_replay_404_for_other_tenant(api_client):
    client, staff = _staff_client(api_client)
    other_ep = WebhookEndpointFactory()
    d = WebhookDeliveryFactory(endpoint=other_ep, status=DeliveryStatus.DLQ)
    r = client.post(f"/api/admin/webhooks/dlq/{d.id}/replay")
    assert r.status_code == 404


def test_dlq_replay_404_for_non_dlq(api_client):
    client, staff = _staff_client(api_client)
    ep = WebhookEndpointFactory(tenant=staff)
    d = WebhookDeliveryFactory(endpoint=ep, status=DeliveryStatus.PENDING)
    r = client.post(f"/api/admin/webhooks/dlq/{d.id}/replay")
    assert r.status_code == 404
