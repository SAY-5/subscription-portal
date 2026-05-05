"""Tests that DRF errors come back wrapped in our envelope."""
from __future__ import annotations

import pytest

pytestmark = pytest.mark.django_db


def test_unauthenticated_returns_envelope(api_client):
    resp = api_client.get("/api/me/plan")
    assert resp.status_code == 401
    assert {"code", "message", "retryable", "request_id"} <= set(resp.data.keys())


def test_request_id_propagates_from_header(api_client, user):
    from rest_framework_simplejwt.tokens import RefreshToken

    refresh = RefreshToken.for_user(user)
    resp = api_client.get(
        "/api/me/plan",
        HTTP_AUTHORIZATION=f"Bearer {refresh.access_token}",
        HTTP_X_REQUEST_ID="test-rid-123",
    )
    assert resp.headers.get("X-Request-ID") == "test-rid-123"
