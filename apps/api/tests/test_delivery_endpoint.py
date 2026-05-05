"""Tests for GET/PATCH /api/me/delivery."""
from __future__ import annotations

import pytest

from apps.delivery.factories import DeliveryPreferenceFactory
from apps.plans.factories import SubscriptionFactory

pytestmark = pytest.mark.django_db


def _valid_address() -> dict:
    return {
        "line1": "1 Main St",
        "line2": "Apt 2",
        "city": "Springfield",
        "region": "IL",
        "postal_code": "62704",
        "country": "US",
    }


def test_get_delivery_creates_default_when_missing(auth_client, user):
    SubscriptionFactory(user=user)
    resp = auth_client.get("/api/me/delivery")
    assert resp.status_code == 200
    assert resp.data["frequency"] == "monthly"
    assert resp.data["preferred_dow"] == 0


def test_get_delivery_returns_existing(auth_client, user):
    sub = SubscriptionFactory(user=user)
    DeliveryPreferenceFactory(subscription=sub, frequency="weekly", preferred_dow=4)
    resp = auth_client.get("/api/me/delivery")
    assert resp.status_code == 200
    assert resp.data["frequency"] == "weekly"
    assert resp.data["preferred_dow"] == 4


def test_patch_delivery_happy_path(auth_client, user):
    SubscriptionFactory(user=user)
    payload = {
        "frequency": "biweekly",
        "preferred_dow": 3,
        "address": _valid_address(),
    }
    resp = auth_client.patch("/api/me/delivery", data=payload, format="json")
    assert resp.status_code == 200, resp.data
    assert resp.data["frequency"] == "biweekly"
    assert resp.data["preferred_dow"] == 3
    assert resp.data["address"]["city"] == "Springfield"


def test_patch_delivery_rejects_invalid_dow(auth_client, user):
    SubscriptionFactory(user=user)
    resp = auth_client.patch(
        "/api/me/delivery",
        data={"preferred_dow": 7},
        format="json",
    )
    assert resp.status_code == 400
    assert resp.data["code"] == "validation_error" or resp.data["code"] == "invalid"


def test_patch_delivery_rejects_invalid_frequency(auth_client, user):
    SubscriptionFactory(user=user)
    resp = auth_client.patch(
        "/api/me/delivery",
        data={"frequency": "annually"},
        format="json",
    )
    assert resp.status_code == 400


def test_patch_delivery_rejects_missing_address_fields(auth_client, user):
    SubscriptionFactory(user=user)
    bad_address = {"line1": "x"}
    resp = auth_client.patch(
        "/api/me/delivery",
        data={"address": bad_address},
        format="json",
    )
    assert resp.status_code == 400


def test_get_delivery_returns_404_when_no_subscription(auth_client):
    resp = auth_client.get("/api/me/delivery")
    assert resp.status_code == 404
