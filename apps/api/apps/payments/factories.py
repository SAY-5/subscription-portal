"""Payment method factories."""
from __future__ import annotations

import factory

from apps.accounts.factories import UserFactory

from .models import CardBrand, PaymentMethod


class PaymentMethodFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = PaymentMethod

    user = factory.SubFactory(UserFactory)
    provider = "fake"
    provider_token = factory.Sequence(lambda n: f"tok_fake_{n:032d}")
    brand = CardBrand.VISA
    last4 = "4242"
    is_default = False
