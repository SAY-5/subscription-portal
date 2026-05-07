"""Webhook event dispatch — turns a domain event into queued deliveries.

A single ``dispatch(event_type, tenant, payload)`` call enqueues a
``WebhookDelivery`` row per matching active endpoint. Deliveries are
``pending`` and ``scheduled_for`` is set to ``now`` so the worker picks
them up on its next tick.
"""
from __future__ import annotations

from typing import Any

from django.contrib.auth import get_user_model
from django.utils import timezone

from .models import DeliveryStatus, WebhookDelivery, WebhookEndpoint


def dispatch(event_type: str, tenant: Any, payload: dict) -> list[WebhookDelivery]:
    """Enqueue deliveries for ``event_type``; returns the created rows.

    ``tenant`` may be a User instance or a User id; either is accepted so
    callers in signal handlers don't need to re-fetch the user.
    """
    User = get_user_model()
    if not isinstance(tenant, User):
        tenant = User.objects.get(pk=tenant)

    endpoints = WebhookEndpoint.objects.filter(
        tenant=tenant,
        is_active=True,
    )
    now = timezone.now()
    rows = []
    for ep in endpoints:
        if event_type not in (ep.events_subscribed or []):
            continue
        rows.append(
            WebhookDelivery.objects.create(
                endpoint=ep,
                event_type=event_type,
                payload=payload,
                status=DeliveryStatus.PENDING,
                scheduled_for=now,
            )
        )
    return rows
