"""HMAC-SHA256 signing test vectors.

The vector is hand-computed and checked in to lock the contract: any
change to ``canonical_payload_bytes`` or ``sign_payload`` that breaks
existing receivers will fail this test.
"""
from __future__ import annotations

import hashlib
import hmac

import pytest

from apps.webhooks.signing import (
    canonical_payload_bytes,
    sign_payload,
    verify_signature,
)


def test_canonical_payload_is_sorted_and_compact():
    payload = {"b": 2, "a": 1, "c": [3, 1, 2]}
    body = canonical_payload_bytes(payload)
    # Keys sorted; no whitespace; bytes only.
    assert body == b'{"a":1,"b":2,"c":[3,1,2]}'


def test_signature_matches_known_reference():
    """Pinned reference vector — independent of canonical_payload_bytes()."""
    secret = "test-secret-1"
    body = b'{"event":"order.skipped","order_id":42}'
    expected = hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
    # Hard-code the expected hex so a regression in sign_payload itself trips.
    assert expected == "ac4913827c37e6a3de6fa99d0994de54015255a81dbee9d029a2863ab435a318"
    assert sign_payload(secret, body) == expected


def test_signature_round_trip_with_canonical_payload():
    secret = "another-secret"
    payload = {"order_id": 7, "status": "skipped"}
    body = canonical_payload_bytes(payload)
    sig = sign_payload(secret, body)
    assert verify_signature(secret, body, sig) is True


def test_signature_rejects_tampered_body():
    secret = "another-secret"
    body = b'{"order_id":7,"status":"skipped"}'
    sig = sign_payload(secret, body)
    tampered = body.replace(b'7', b'8')
    assert verify_signature(secret, tampered, sig) is False


def test_signature_rejects_wrong_secret():
    body = b'{"order_id":7}'
    sig = sign_payload("real-secret", body)
    assert verify_signature("wrong-secret", body, sig) is False


@pytest.mark.parametrize(
    "payload",
    [
        ({"a": 1},),
        ({"nested": {"deep": [1, 2, 3]}},),
        ({"unicode": "★"},),
    ],
)
def test_canonical_payload_round_trips_through_signature(payload):
    secret = "k"
    body = canonical_payload_bytes(payload)
    assert verify_signature(secret, body, sign_payload(secret, body))
