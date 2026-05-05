"""Pytest fixtures shared across the test suite."""
from __future__ import annotations

import pytest
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken


@pytest.fixture
def api_client() -> APIClient:
    return APIClient()


@pytest.fixture
def auth_client(api_client, user):
    refresh = RefreshToken.for_user(user)
    api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {refresh.access_token}")
    return api_client


@pytest.fixture
def user(db):
    from apps.accounts.factories import UserFactory

    return UserFactory()


@pytest.fixture
def other_user(db):
    from apps.accounts.factories import UserFactory

    return UserFactory()


@pytest.fixture
def plan(db):
    from apps.plans.factories import PlanFactory

    return PlanFactory(name="Standard", price_cents=1999)


@pytest.fixture
def subscription(db, user, plan):
    from apps.plans.factories import SubscriptionFactory

    return SubscriptionFactory(user=user, plan=plan)
