"""Tests for /api/me/payment-methods."""
from __future__ import annotations

import pytest

from apps.payments.factories import PaymentMethodFactory
from apps.payments.models import PaymentMethod

pytestmark = pytest.mark.django_db


def test_list_requires_auth(api_client):
    resp = api_client.get("/api/me/payment-methods")
    assert resp.status_code == 401


def test_list_returns_only_users_methods(auth_client, user, other_user):
    PaymentMethodFactory.create_batch(2, user=user)
    PaymentMethodFactory.create_batch(3, user=other_user)
    resp = auth_client.get("/api/me/payment-methods")
    assert resp.status_code == 200
    assert len(resp.data) == 2


def test_create_first_method_marks_default(auth_client):
    resp = auth_client.post(
        "/api/me/payment-methods",
        data={"provider_token": "client_token_alpha"},
        format="json",
    )
    assert resp.status_code == 201, resp.data
    assert resp.data["is_default"] is True
    assert resp.data["last4"]
    assert len(resp.data["last4"]) == 4


def test_create_subsequent_method_not_default(auth_client, user):
    PaymentMethodFactory(user=user, is_default=True)
    resp = auth_client.post(
        "/api/me/payment-methods",
        data={"provider_token": "client_token_beta"},
        format="json",
    )
    assert resp.status_code == 201
    assert resp.data["is_default"] is False


def test_create_rejects_blank_token(auth_client):
    resp = auth_client.post(
        "/api/me/payment-methods",
        data={"provider_token": ""},
        format="json",
    )
    assert resp.status_code == 400


def test_set_default_swaps_default(auth_client, user):
    a = PaymentMethodFactory(user=user, is_default=True)
    b = PaymentMethodFactory(user=user, is_default=False)
    resp = auth_client.post(f"/api/me/payment-methods/{b.id}/default")
    assert resp.status_code == 200
    a.refresh_from_db()
    b.refresh_from_db()
    assert a.is_default is False
    assert b.is_default is True


def test_set_default_404_for_unknown(auth_client):
    resp = auth_client.post("/api/me/payment-methods/99999/default")
    assert resp.status_code == 404


def test_delete_method(auth_client, user):
    pm = PaymentMethodFactory(user=user)
    resp = auth_client.delete(f"/api/me/payment-methods/{pm.id}")
    assert resp.status_code == 204
    assert not PaymentMethod.objects.filter(id=pm.id).exists()


def test_delete_default_promotes_another(auth_client, user):
    a = PaymentMethodFactory(user=user, is_default=True)
    b = PaymentMethodFactory(user=user, is_default=False)
    resp = auth_client.delete(f"/api/me/payment-methods/{a.id}")
    assert resp.status_code == 204
    b.refresh_from_db()
    assert b.is_default is True


def test_delete_404_for_other_user(auth_client, other_user):
    pm = PaymentMethodFactory(user=other_user)
    resp = auth_client.delete(f"/api/me/payment-methods/{pm.id}")
    assert resp.status_code == 404
