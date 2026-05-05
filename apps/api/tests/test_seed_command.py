"""Tests for the seed_demo management command."""
from __future__ import annotations

import pytest
from django.core.management import call_command

from apps.payments.models import PaymentMethod
from apps.plans.models import Plan, Subscription

pytestmark = pytest.mark.django_db


def test_seed_demo_creates_plans_and_demo_user():
    call_command("seed_demo")
    assert Plan.objects.count() == 3
    assert Subscription.objects.filter(user__email="demo@example.com").exists()
    assert PaymentMethod.objects.filter(user__email="demo@example.com").exists()


def test_seed_demo_is_idempotent():
    call_command("seed_demo")
    call_command("seed_demo")
    assert Plan.objects.count() == 3
