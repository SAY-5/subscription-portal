"""Coverage for the seed_bench management command."""
from __future__ import annotations

from io import StringIO

import pytest
from django.contrib.auth import get_user_model
from django.core.management import call_command

from apps.orders.models import Order, OrderStatus

pytestmark = pytest.mark.django_db


def test_seed_bench_creates_user_and_orders():
    out = StringIO()
    call_command("seed_bench", "--orders", "5", stdout=out)
    User = get_user_model()
    user = User.objects.get(email="bench@example.com")
    assert user.subscriptions.first() is not None
    orders = Order.objects.filter(subscription=user.subscriptions.first())
    assert orders.count() == 5
    assert all(o.status == OrderStatus.SCHEDULED for o in orders)
    assert "Bench user ready" in out.getvalue()


def test_seed_bench_is_idempotent():
    call_command("seed_bench", "--orders", "3")
    call_command("seed_bench", "--orders", "7")
    User = get_user_model()
    user = User.objects.get(email="bench@example.com")
    orders = Order.objects.filter(subscription=user.subscriptions.first())
    # Re-seeding wipes prior orders and resets to the new count.
    assert orders.count() == 7
