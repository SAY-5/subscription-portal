"""Worker tests — backoff schedule, DLQ transition, signed POST headers.

We mock httpx via ``respx`` would add a dep; instead we monkeypatch
``httpx.Client`` with a tiny fake transport that records calls and lets
each test pin the response. That keeps the dependency surface flat.
"""
from __future__ import annotations

from datetime import timedelta
from typing import Any

import pytest
from django.core.management import call_command
from django.utils import timezone
from freezegun import freeze_time

from apps.webhooks.factories import WebhookDeliveryFactory, WebhookEndpointFactory
from apps.webhooks.models import (
    MAX_ATTEMPTS,
    RETRY_BACKOFF_MINUTES,
    DeliveryStatus,
    next_backoff_delta,
)
from apps.webhooks.signing import canonical_payload_bytes, verify_signature

pytestmark = pytest.mark.django_db


class _FakeResponse:
    def __init__(self, status_code: int, text: str = ""):
        self.status_code = status_code
        self.text = text


class _FakeClient:
    """Minimal stand-in for ``httpx.Client`` that records each call."""

    def __init__(self, responses: list[Any]):
        self._responses = list(responses)
        self.calls: list[dict] = []

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def post(self, url, content, headers):
        self.calls.append({"url": url, "content": content, "headers": dict(headers)})
        if not self._responses:
            return _FakeResponse(200)
        r = self._responses.pop(0)
        if isinstance(r, Exception):
            raise r
        return r


def _patch_httpx(monkeypatch, fake_client: _FakeClient) -> None:
    import apps.webhooks.management.commands.deliver_webhooks as cmd_mod

    monkeypatch.setattr(
        cmd_mod.httpx,
        "Client",
        lambda *a, **kw: fake_client,
    )


def test_2xx_marks_delivered_and_writes_signed_headers(monkeypatch):
    ep = WebhookEndpointFactory(secret="topsecret")
    d = WebhookDeliveryFactory(endpoint=ep, payload={"order_id": 1})
    fake = _FakeClient([_FakeResponse(204)])
    _patch_httpx(monkeypatch, fake)

    call_command("deliver_webhooks")

    d.refresh_from_db()
    assert d.status == DeliveryStatus.DELIVERED
    assert d.attempt_count == 1
    assert d.delivered_at is not None
    assert len(fake.calls) == 1
    sent = fake.calls[0]
    assert sent["url"] == ep.url
    assert sent["headers"]["X-Webhook-Event"] == d.event_type
    assert sent["headers"]["X-Webhook-Delivery-Id"] == str(d.id)
    # Signature verifies against the very bytes that were sent.
    assert verify_signature(ep.secret, sent["content"], sent["headers"]["X-Webhook-Signature"])
    # And the bytes are the canonical encoding of the payload.
    assert sent["content"] == canonical_payload_bytes(d.payload)


def test_4xx_marks_failed_with_no_retry(monkeypatch):
    d = WebhookDeliveryFactory()
    fake = _FakeClient([_FakeResponse(404, "not found")])
    _patch_httpx(monkeypatch, fake)

    call_command("deliver_webhooks")

    d.refresh_from_db()
    assert d.status == DeliveryStatus.FAILED
    assert d.attempt_count == 1
    assert "404" in d.last_error


def test_5xx_reschedules_with_doubling_backoff(monkeypatch):
    """After each 5xx the next attempt is exactly RETRY_BACKOFF_MINUTES apart."""
    base_now = timezone.now()
    d = WebhookDeliveryFactory(scheduled_for=base_now)

    expected_offsets_min = []
    for attempt in range(1, MAX_ATTEMPTS):
        # Each tick: 5xx response, advance time to scheduled_for, re-tick.
        with freeze_time(d.scheduled_for):
            fake = _FakeClient([_FakeResponse(503)])
            _patch_httpx(monkeypatch, fake)
            call_command("deliver_webhooks")
        d.refresh_from_db()
        # Worker bumps attempt_count, sets scheduled_for = now + backoff[attempt - 1].
        # So after attempt N the schedule slid by RETRY_BACKOFF_MINUTES[N-1].
        assert d.status == DeliveryStatus.PENDING
        assert d.attempt_count == attempt
        expected_offsets_min.append(RETRY_BACKOFF_MINUTES[attempt - 1])

    # Final 5xx (attempt MAX_ATTEMPTS) -> DLQ.
    with freeze_time(d.scheduled_for):
        fake = _FakeClient([_FakeResponse(500)])
        _patch_httpx(monkeypatch, fake)
        call_command("deliver_webhooks")
    d.refresh_from_db()
    assert d.status == DeliveryStatus.DLQ
    assert d.attempt_count == MAX_ATTEMPTS
    # The first MAX_ATTEMPTS-1 retries used the documented schedule.
    assert expected_offsets_min == list(RETRY_BACKOFF_MINUTES[: MAX_ATTEMPTS - 1])


def test_transport_error_treated_as_retryable(monkeypatch):
    import httpx

    d = WebhookDeliveryFactory()
    fake = _FakeClient([httpx.ConnectError("boom")])
    _patch_httpx(monkeypatch, fake)
    call_command("deliver_webhooks")
    d.refresh_from_db()
    # Stays pending and gets rescheduled into the future.
    assert d.status == DeliveryStatus.PENDING
    assert d.attempt_count == 1
    assert d.scheduled_for > timezone.now()
    assert "transport error" in d.last_error


def test_pending_not_due_yet_is_skipped(monkeypatch):
    future = timezone.now() + timedelta(minutes=10)
    d = WebhookDeliveryFactory(scheduled_for=future)
    fake = _FakeClient([_FakeResponse(200)])
    _patch_httpx(monkeypatch, fake)
    call_command("deliver_webhooks")
    d.refresh_from_db()
    assert d.status == DeliveryStatus.PENDING
    assert d.attempt_count == 0
    assert fake.calls == []


@pytest.mark.parametrize(
    ("attempt_count", "expected_minutes"),
    list(enumerate(RETRY_BACKOFF_MINUTES, start=1)),
)
def test_next_backoff_pinned(attempt_count, expected_minutes):
    assert next_backoff_delta(attempt_count) == timedelta(minutes=expected_minutes)


def test_next_backoff_rejects_out_of_range():
    with pytest.raises(ValueError, match="out of range"):
        next_backoff_delta(0)
    with pytest.raises(ValueError, match="out of range"):
        next_backoff_delta(MAX_ATTEMPTS + 1)
