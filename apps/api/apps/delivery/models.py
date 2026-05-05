"""Delivery preference model."""
from __future__ import annotations

from django.db import models


class DeliveryFrequency(models.TextChoices):
    WEEKLY = "weekly", "Weekly"
    BIWEEKLY = "biweekly", "Bi-weekly"
    MONTHLY = "monthly", "Monthly"


def default_address() -> dict:
    return {"line1": "", "line2": "", "city": "", "region": "", "postal_code": "", "country": ""}


class DeliveryPreference(models.Model):
    subscription = models.OneToOneField(
        "plans.Subscription",
        on_delete=models.CASCADE,
        related_name="delivery_preference",
    )
    frequency = models.CharField(
        max_length=16,
        choices=DeliveryFrequency.choices,
        default=DeliveryFrequency.MONTHLY,
    )
    # 0 = Monday, 6 = Sunday (ISO).
    preferred_dow = models.PositiveSmallIntegerField(default=0)
    address = models.JSONField(default=default_address)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]

    def __str__(self) -> str:
        return f"DeliveryPreference(sub={self.subscription_id}, {self.frequency})"
