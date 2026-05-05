"""Payment provider abstraction.

To swap in a real processor (e.g. Stripe), implement ``PaymentProvider`` and
set ``PAYMENT_PROVIDER`` in settings to the dotted path of the new class.
The current default is ``FakePaymentProvider`` which returns deterministic
tokens and never makes a network call — keeping CI hermetic.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class PaymentMethodDetails:
    """Provider-returned card metadata. brand + last4 only — never the PAN."""

    provider_token: str
    brand: str
    last4: str


class PaymentProvider(Protocol):
    """Pluggable payment provider interface.

    Real-world implementations would call out to Stripe / Adyen / Braintree
    here, returning the brand + last4 from the tokenisation response. The
    contract intentionally hides PCI surface area from the rest of the app.
    """

    def tokenize(self, raw_token: str) -> PaymentMethodDetails:
        """Translate a client-side token into stored metadata."""
        ...
