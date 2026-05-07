"""Webhook endpoint + delivery models.

Tenant model — for now ``tenant`` is an alias for the existing User table:
the portal is single-tenant per JWT, so each user owns their own webhook
endpoints. Migrating to a separate Tenant model later is purely a FK swap.

Retry policy: ``RETRY_BACKOFF_MINUTES`` defines the delay until the *next*
attempt after the Nth attempt fails with a 5xx/timeout. The schedule is
``(1, 2, 4, 8, 16)`` minutes for attempts 1..5. After 5 failed attempts the
delivery transitions to ``dlq``. 4xx responses move directly to ``failed``
without retry — they signal a client error the receiver won't recover from.

The constants are exported so tests can pin the schedule against a known
reference vector.
"""
from __future__ import annotations

import hashlib
from datetime import timedelta

from django.conf import settings
from django.db import models

# Public retry schedule — minutes until the *next* attempt after attempt N.
RETRY_BACKOFF_MINUTES = (1, 2, 4, 8, 16)
MAX_ATTEMPTS = 5


class WebhookEvent(models.TextChoices):
    ORDER_SKIPPED = "order.skipped", "Order skipped"
    ORDER_RESCHEDULED = "order.rescheduled", "Order rescheduled"
    ORDER_CANCELLED = "order.cancelled", "Order cancelled"


class WebhookEndpoint(models.Model):
    """A tenant-configured outbound webhook destination.

    ``secret_hash`` stores SHA-256(secret) so a leak of the DB never leaks the
    HMAC secret in plaintext. The signing path uses the original secret which
    must be re-supplied via the admin API or recreated.
    """

    tenant = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="webhook_endpoints",
    )
    url = models.URLField()
    secret_hash = models.CharField(max_length=64)  # sha256 hex
    secret = models.CharField(max_length=128)  # used for HMAC; rotated on demand
    events_subscribed = models.JSONField(default=list)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["id"]
        indexes = [models.Index(fields=["tenant", "is_active"])]

    def __str__(self) -> str:
        return f"WebhookEndpoint(tenant={self.tenant_id}, url={self.url})"

    def save(self, *args, **kwargs) -> None:
        if self.secret and not self.secret_hash:
            self.secret_hash = hashlib.sha256(self.secret.encode("utf-8")).hexdigest()
        super().save(*args, **kwargs)


class DeliveryStatus(models.TextChoices):
    PENDING = "pending", "Pending"
    DELIVERED = "delivered", "Delivered"
    FAILED = "failed", "Failed"
    DLQ = "dlq", "Dead-letter queue"


class WebhookDelivery(models.Model):
    """A single attempt to deliver a webhook payload to an endpoint."""

    endpoint = models.ForeignKey(
        WebhookEndpoint,
        on_delete=models.CASCADE,
        related_name="deliveries",
    )
    event_type = models.CharField(max_length=64, choices=WebhookEvent.choices)
    payload = models.JSONField()
    attempt_count = models.PositiveSmallIntegerField(default=0)
    status = models.CharField(
        max_length=16,
        choices=DeliveryStatus.choices,
        default=DeliveryStatus.PENDING,
    )
    last_error = models.TextField(blank=True, default="")
    scheduled_for = models.DateTimeField()
    delivered_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["scheduled_for", "id"]
        indexes = [
            models.Index(fields=["status", "scheduled_for"]),
            models.Index(fields=["endpoint", "status"]),
        ]

    def __str__(self) -> str:
        return f"WebhookDelivery(id={self.id}, status={self.status}, attempts={self.attempt_count})"


def next_backoff_delta(attempt_count: int) -> timedelta:
    """Return the delay until the next retry given the *current* attempt_count.

    ``attempt_count`` is the number of attempts already made. After the Nth
    attempt fails (5xx/timeout), the next attempt is scheduled at
    ``scheduled_for + RETRY_BACKOFF_MINUTES[attempt_count - 1]`` minutes.
    """
    if attempt_count < 1 or attempt_count > len(RETRY_BACKOFF_MINUTES):
        raise ValueError(f"attempt_count out of range: {attempt_count}")
    return timedelta(minutes=RETRY_BACKOFF_MINUTES[attempt_count - 1])
