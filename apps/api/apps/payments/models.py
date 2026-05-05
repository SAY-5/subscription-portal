"""Payment method model. Stores brand + last4 only — never the raw PAN."""
from __future__ import annotations

from django.conf import settings
from django.db import models


class CardBrand(models.TextChoices):
    VISA = "visa", "Visa"
    MASTERCARD = "mastercard", "Mastercard"
    AMEX = "amex", "American Express"
    DISCOVER = "discover", "Discover"
    UNKNOWN = "unknown", "Unknown"


class PaymentMethod(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="payment_methods",
    )
    provider = models.CharField(max_length=32, default="fake")
    provider_token = models.CharField(max_length=128)
    brand = models.CharField(max_length=16, choices=CardBrand.choices, default=CardBrand.UNKNOWN)
    last4 = models.CharField(max_length=4)
    is_default = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-is_default", "-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["user", "provider_token"],
                name="payment_unique_user_provider_token",
            ),
        ]

    def __str__(self) -> str:
        marker = " (default)" if self.is_default else ""
        return f"{self.brand} ****{self.last4}{marker}"
