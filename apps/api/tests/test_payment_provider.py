"""Unit tests for the payment provider abstraction."""
from __future__ import annotations

import pytest

from apps.payments.providers.fake import FakePaymentProvider
from apps.payments.providers.loader import get_payment_provider


def test_fake_provider_is_deterministic():
    provider = FakePaymentProvider()
    a = provider.tokenize("alpha-token")
    b = provider.tokenize("alpha-token")
    assert a == b


def test_fake_provider_different_tokens_differ():
    provider = FakePaymentProvider()
    a = provider.tokenize("alpha-token")
    b = provider.tokenize("beta-token")
    assert a.provider_token != b.provider_token


def test_fake_provider_returns_known_brand():
    provider = FakePaymentProvider()
    details = provider.tokenize("anything")
    assert details.brand in FakePaymentProvider.BRANDS
    assert len(details.last4) == 4
    assert details.last4.isdigit()


def test_fake_provider_rejects_blank():
    provider = FakePaymentProvider()
    with pytest.raises(ValueError, match="non-empty"):
        provider.tokenize("")


def test_loader_returns_instance(settings):
    provider = get_payment_provider()
    assert isinstance(provider, FakePaymentProvider)
