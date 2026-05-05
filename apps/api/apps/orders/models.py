"""Order model + state machine."""
from __future__ import annotations

from django.db import models


class OrderStatus(models.TextChoices):
    SCHEDULED = "scheduled", "Scheduled"
    SKIPPED = "skipped", "Skipped"
    SHIPPED = "shipped", "Shipped"
    CANCELLED = "cancelled", "Cancelled"


class Order(models.Model):
    """A scheduled fulfilment for a subscription period."""

    subscription = models.ForeignKey(
        "plans.Subscription",
        on_delete=models.CASCADE,
        related_name="orders",
    )
    status = models.CharField(
        max_length=16,
        choices=OrderStatus.choices,
        default=OrderStatus.SCHEDULED,
    )
    scheduled_for = models.DateTimeField()
    total_cents = models.PositiveIntegerField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["scheduled_for"]
        indexes = [
            models.Index(fields=["subscription", "status"]),
            models.Index(fields=["scheduled_for"]),
        ]

    def __str__(self) -> str:
        return f"Order(sub={self.subscription_id}, {self.status}, {self.scheduled_for:%Y-%m-%d})"

    @property
    def is_terminal(self) -> bool:
        return self.status in {OrderStatus.SHIPPED, OrderStatus.CANCELLED, OrderStatus.SKIPPED}
