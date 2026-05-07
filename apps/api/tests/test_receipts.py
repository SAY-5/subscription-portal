"""PDF receipt tests — magic bytes, byte-stable determinism, signed URL."""
from __future__ import annotations

import hashlib
import time

import pytest

from apps.orders.factories import OrderFactory
from apps.orders.receipts import (
    render_receipt_pdf,
    sign_receipt_url,
    verify_receipt_signature,
)
from apps.plans.factories import PlanFactory, SubscriptionFactory

pytestmark = pytest.mark.django_db


def test_receipt_starts_with_pdf_magic():
    sub = SubscriptionFactory(plan=PlanFactory(name="Standard", price_cents=1999))
    order = OrderFactory(subscription=sub, total_cents=1999)
    pdf = render_receipt_pdf(order)
    assert pdf.startswith(b"%PDF-")
    assert b"%%EOF" in pdf[-1024:]


def test_receipt_contains_order_id_in_pdf_text():
    # Find the order id in the literal PDF body — easier than parsing.
    sub = SubscriptionFactory(plan=PlanFactory(name="Standard", price_cents=1999))
    order = OrderFactory(subscription=sub, total_cents=1999)
    pdf = render_receipt_pdf(order)
    # ReportLab encodes strings; assert the order id digits appear somewhere.
    assert str(order.id).encode() in pdf


def test_receipt_is_byte_identical_across_runs():
    """Same input -> same bytes -> stable sha256.

    Determinism is what makes the receipt cacheable behind a signed URL.
    A drift here means we leaked wall-clock time, a random uuid, or
    similar non-determinism into the document.
    """
    sub = SubscriptionFactory(plan=PlanFactory(name="Standard", price_cents=2499))
    order = OrderFactory(subscription=sub, total_cents=2499)
    pdf_a = render_receipt_pdf(order)
    pdf_b = render_receipt_pdf(order)
    assert pdf_a == pdf_b
    assert hashlib.sha256(pdf_a).hexdigest() == hashlib.sha256(pdf_b).hexdigest()


def test_signed_url_round_trip():
    expires = int(time.time()) + 3600
    sig = sign_receipt_url(order_id=42, expires_at=expires)
    assert verify_receipt_signature(42, expires, sig) is True
    # Tampered order_id, expires, or signature -> reject.
    assert verify_receipt_signature(43, expires, sig) is False
    assert verify_receipt_signature(42, expires + 1, sig) is False
    assert verify_receipt_signature(42, expires, "0" * 64) is False


def test_get_receipt_url_returns_signed_link(auth_client, user):
    sub = SubscriptionFactory(user=user)
    order = OrderFactory(subscription=sub)
    r = auth_client.get(f"/api/me/orders/{order.id}/receipt.pdf")
    assert r.status_code == 200, r.data
    assert "url" in r.data
    assert "expires_at" in r.data
    assert f"/receipts/orders/{order.id}.pdf" in r.data["url"]
    assert "sig=" in r.data["url"]
    assert "expires=" in r.data["url"]


def test_following_signed_url_streams_pdf(auth_client, user, api_client):
    sub = SubscriptionFactory(user=user)
    order = OrderFactory(subscription=sub)
    r = auth_client.get(f"/api/me/orders/{order.id}/receipt.pdf")
    assert r.status_code == 200
    # Strip the host/scheme; api_client treats the url as a path.
    from urllib.parse import urlparse

    parsed = urlparse(r.data["url"])
    follow_path = parsed.path + "?" + parsed.query

    # No auth header — the signed URL is the only proof of access.
    streamed = api_client.get(follow_path)
    assert streamed.status_code == 200, streamed.content
    assert streamed["Content-Type"] == "application/pdf"
    assert streamed.content.startswith(b"%PDF-")
    # Determinism contract: header and recomputed hash agree.
    expected_hash = hashlib.sha256(streamed.content).hexdigest()
    assert streamed["X-Receipt-SHA256"] == expected_hash


def test_expired_signed_url_rejected(auth_client, user, api_client):
    sub = SubscriptionFactory(user=user)
    order = OrderFactory(subscription=sub)
    expires = int(time.time()) - 1  # already expired
    sig = sign_receipt_url(order.id, expires)
    r = api_client.get(f"/receipts/orders/{order.id}.pdf?expires={expires}&sig={sig}")
    assert r.status_code == 403


def test_tampered_signed_url_rejected(api_client):
    expires = int(time.time()) + 60
    r = api_client.get(f"/receipts/orders/1.pdf?expires={expires}&sig={'0' * 64}")
    assert r.status_code == 403


def test_missing_signature_rejected(api_client):
    r = api_client.get("/receipts/orders/1.pdf")
    assert r.status_code == 403


def test_byte_stable_e2e_through_signed_url(auth_client, user, api_client):
    """End-to-end: hash of bytes returned by the streaming endpoint is stable."""
    sub = SubscriptionFactory(user=user)
    order = OrderFactory(subscription=sub)
    # Fetch twice; hashes must match.
    hashes = []
    for _ in range(2):
        url_resp = auth_client.get(f"/api/me/orders/{order.id}/receipt.pdf")
        from urllib.parse import urlparse

        parsed = urlparse(url_resp.data["url"])
        streamed = api_client.get(parsed.path + "?" + parsed.query)
        assert streamed.status_code == 200
        hashes.append(hashlib.sha256(streamed.content).hexdigest())
    assert hashes[0] == hashes[1], "PDF bytes drifted across two fetches"
