"""Tests for GET /api/me/plan."""
from __future__ import annotations

import pytest

from apps.plans.factories import SubscriptionFactory
from apps.plans.models import SubscriptionStatus

pytestmark = pytest.mark.django_db


def test_get_plan_unauthenticated_returns_401(api_client):
    resp = api_client.get("/api/me/plan")
    assert resp.status_code == 401
    assert resp.data["code"] == "authentication_failed" or resp.data["code"] == "not_authenticated"


def test_get_plan_returns_active_subscription(auth_client, user):
    sub = SubscriptionFactory(user=user)
    resp = auth_client.get("/api/me/plan")
    assert resp.status_code == 200, resp.data
    assert resp.data["id"] == sub.id
    assert resp.data["status"] == "active"
    assert "plan" in resp.data
    assert resp.data["plan"]["price"] == "19.99"
    assert resp.data["plan"]["billing_cycle"] == "monthly"


def test_get_plan_returns_404_when_no_subscription(auth_client):
    resp = auth_client.get("/api/me/plan")
    assert resp.status_code == 404
    assert resp.data["code"] == "not_found"


def test_get_plan_excludes_cancelled_subscriptions(auth_client, user):
    SubscriptionFactory(user=user, status=SubscriptionStatus.CANCELLED)
    resp = auth_client.get("/api/me/plan")
    assert resp.status_code == 404


def test_get_plan_isolates_users(auth_client, other_user):
    # Other user has a subscription; current user does not.
    SubscriptionFactory(user=other_user)
    resp = auth_client.get("/api/me/plan")
    assert resp.status_code == 404
