"""Tests for GET/POST /api/me/orders."""
from __future__ import annotations

from datetime import timedelta

import pytest
from django.utils import timezone

from apps.orders.factories import OrderFactory
from apps.orders.models import OrderStatus
from apps.plans.factories import SubscriptionFactory

pytestmark = pytest.mark.django_db


def test_list_orders_requires_auth(api_client):
    resp = api_client.get("/api/me/orders")
    assert resp.status_code == 401


def test_list_orders_returns_only_users_orders(auth_client, user, other_user):
    sub_a = SubscriptionFactory(user=user)
    sub_b = SubscriptionFactory(user=other_user)
    OrderFactory.create_batch(3, subscription=sub_a)
    OrderFactory.create_batch(2, subscription=sub_b)
    resp = auth_client.get("/api/me/orders")
    assert resp.status_code == 200
    assert len(resp.data["results"]) == 3


def test_list_orders_paginates_with_cursor(auth_client, user):
    sub = SubscriptionFactory(user=user)
    base = timezone.now() + timedelta(days=1)
    for i in range(25):
        OrderFactory(subscription=sub, scheduled_for=base + timedelta(days=i))
    resp = auth_client.get("/api/me/orders?limit=10")
    assert resp.status_code == 200
    assert resp.data["next"] is not None
    assert len(resp.data["results"]) <= 20


def test_skip_order_marks_skipped(auth_client, user):
    sub = SubscriptionFactory(user=user)
    order = OrderFactory(subscription=sub, status=OrderStatus.SCHEDULED)
    resp = auth_client.post(f"/api/me/orders/{order.id}/skip")
    assert resp.status_code == 200, resp.data
    assert resp.data["status"] == "skipped"
    order.refresh_from_db()
    assert order.status == OrderStatus.SKIPPED


def test_skip_order_rejects_terminal_status(auth_client, user):
    sub = SubscriptionFactory(user=user)
    order = OrderFactory(subscription=sub, status=OrderStatus.SHIPPED)
    resp = auth_client.post(f"/api/me/orders/{order.id}/skip")
    assert resp.status_code == 400
    order.refresh_from_db()
    assert order.status == OrderStatus.SHIPPED


def test_skip_order_404_for_other_user(auth_client, other_user):
    sub = SubscriptionFactory(user=other_user)
    order = OrderFactory(subscription=sub)
    resp = auth_client.post(f"/api/me/orders/{order.id}/skip")
    assert resp.status_code == 404


def test_reschedule_order_happy_path(auth_client, user):
    sub = SubscriptionFactory(user=user)
    order = OrderFactory(subscription=sub)
    new_date = (timezone.now() + timedelta(days=10)).isoformat()
    resp = auth_client.post(
        f"/api/me/orders/{order.id}/reschedule",
        data={"scheduled_for": new_date},
        format="json",
    )
    assert resp.status_code == 200, resp.data
    order.refresh_from_db()
    # Compare to second precision to avoid microsecond drift.
    assert abs((order.scheduled_for - timezone.now() - timedelta(days=10)).total_seconds()) < 5


def test_reschedule_order_rejects_past(auth_client, user):
    sub = SubscriptionFactory(user=user)
    order = OrderFactory(subscription=sub)
    past = (timezone.now() - timedelta(days=1)).isoformat()
    resp = auth_client.post(
        f"/api/me/orders/{order.id}/reschedule",
        data={"scheduled_for": past},
        format="json",
    )
    assert resp.status_code == 400


def test_reschedule_order_rejects_too_soon(auth_client, user):
    sub = SubscriptionFactory(user=user)
    order = OrderFactory(subscription=sub)
    soon = (timezone.now() + timedelta(hours=1)).isoformat()
    resp = auth_client.post(
        f"/api/me/orders/{order.id}/reschedule",
        data={"scheduled_for": soon},
        format="json",
    )
    assert resp.status_code == 400


def test_reschedule_order_rejects_terminal(auth_client, user):
    sub = SubscriptionFactory(user=user)
    order = OrderFactory(subscription=sub, status=OrderStatus.SKIPPED)
    new_date = (timezone.now() + timedelta(days=10)).isoformat()
    resp = auth_client.post(
        f"/api/me/orders/{order.id}/reschedule",
        data={"scheduled_for": new_date},
        format="json",
    )
    assert resp.status_code == 400
