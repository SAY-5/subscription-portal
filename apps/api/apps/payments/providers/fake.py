"""In-process fake payment provider used in dev + tests."""
from __future__ import annotations

import hashlib

from . import PaymentMethodDetails


class FakePaymentProvider:
    """Deterministic fake — same input token yields the same brand + last4.

    The mapping uses a hash of the input so tests can rely on stable values
    without coupling to provider-specific behaviour.
    """

    BRANDS = ("visa", "mastercard", "amex", "discover")

    def tokenize(self, raw_token: str) -> PaymentMethodDetails:
        if not raw_token or not raw_token.strip():
            raise ValueError("raw_token must be a non-empty string")
        digest = hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
        brand = self.BRANDS[int(digest[:2], 16) % len(self.BRANDS)]
        last4 = digest[-4:].translate(str.maketrans("abcdef", "012345"))
        return PaymentMethodDetails(
            provider_token=f"tok_fake_{digest[:16]}",
            brand=brand,
            last4=last4,
        )
