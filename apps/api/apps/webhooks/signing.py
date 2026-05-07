"""HMAC-SHA256 webhook payload signing.

The signature is computed over the *raw bytes* of the JSON body — never
over a re-serialised payload — so receivers can reproduce the digest
exactly. Headers sent with each delivery:

    X-Webhook-Signature: hex(hmac_sha256(secret, body_bytes))
    X-Webhook-Event: <event_type>
    X-Webhook-Delivery-Id: <id>

The receiver verifies by recomputing the HMAC against the body it received
and comparing with ``hmac.compare_digest`` to avoid timing leaks.
"""
from __future__ import annotations

import hashlib
import hmac
import json


def canonical_payload_bytes(payload: dict) -> bytes:
    """Serialise ``payload`` deterministically so signing is reproducible."""
    return json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")


def sign_payload(secret: str, payload_bytes: bytes) -> str:
    return hmac.new(
        secret.encode("utf-8"),
        payload_bytes,
        hashlib.sha256,
    ).hexdigest()


def verify_signature(secret: str, payload_bytes: bytes, signature: str) -> bool:
    expected = sign_payload(secret, payload_bytes)
    return hmac.compare_digest(expected, signature)
