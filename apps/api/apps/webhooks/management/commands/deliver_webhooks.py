"""Deliver pending webhook rows.

Run-once mode (default): pull every pending row whose ``scheduled_for`` is
already due, attempt delivery, persist the new state, exit.

Loop mode (``--loop``): re-poll every ``--interval`` seconds. Useful for
local dev.
"""
from __future__ import annotations

import time
from typing import Any

import httpx
from django.core.management.base import BaseCommand
from django.utils import timezone

from apps.webhooks.models import (
    MAX_ATTEMPTS,
    DeliveryStatus,
    WebhookDelivery,
    next_backoff_delta,
)
from apps.webhooks.signing import canonical_payload_bytes, sign_payload


class Command(BaseCommand):
    help = "Deliver pending webhook payloads"

    def add_arguments(self, parser):
        parser.add_argument("--loop", action="store_true")
        parser.add_argument("--interval", type=int, default=5)
        parser.add_argument("--timeout", type=float, default=5.0)
        # Allows tests to inject a mock transport.
        parser.add_argument("--limit", type=int, default=100)

    def handle(self, *args, **options) -> None:
        timeout = options["timeout"]
        limit = options["limit"]
        with httpx.Client(timeout=timeout) as client:
            if options["loop"]:
                while True:  # pragma: no cover  - covered indirectly
                    self._tick(client, limit)
                    time.sleep(options["interval"])
            else:
                self._tick(client, limit)

    def _tick(self, client: httpx.Client, limit: int) -> int:
        now = timezone.now()
        pending = list(
            WebhookDelivery.objects.select_related("endpoint")
            .filter(status=DeliveryStatus.PENDING, scheduled_for__lte=now)
            .order_by("scheduled_for", "id")[:limit]
        )
        delivered = 0
        for d in pending:
            self._deliver(client, d)
            if d.status == DeliveryStatus.DELIVERED:
                delivered += 1
        self.stdout.write(f"processed {len(pending)} pending; delivered {delivered}")
        return delivered

    def _deliver(self, client: httpx.Client, d: WebhookDelivery) -> None:
        body = canonical_payload_bytes(d.payload)
        sig = sign_payload(d.endpoint.secret, body)
        headers = {
            "Content-Type": "application/json",
            "X-Webhook-Signature": sig,
            "X-Webhook-Event": d.event_type,
            "X-Webhook-Delivery-Id": str(d.id),
        }
        try:
            resp = client.post(d.endpoint.url, content=body, headers=headers)
            status_code = resp.status_code
            error_body: Any = resp.text[:500]
        except httpx.HTTPError as exc:
            status_code = 0
            error_body = f"transport error: {exc}"
        d.attempt_count += 1

        if 200 <= status_code < 300:
            d.status = DeliveryStatus.DELIVERED
            d.delivered_at = timezone.now()
            d.last_error = ""
        elif 400 <= status_code < 500:
            # Client error — receiver will not recover. Skip retry.
            d.status = DeliveryStatus.FAILED
            d.last_error = f"{status_code}: {error_body}"
        else:
            # 5xx, timeout, or transport error -> retry or DLQ.
            if d.attempt_count >= MAX_ATTEMPTS:
                d.status = DeliveryStatus.DLQ
                d.last_error = f"{status_code}: {error_body}"
            else:
                d.scheduled_for = timezone.now() + next_backoff_delta(d.attempt_count)
                d.last_error = f"{status_code}: {error_body}"
                # Stays PENDING for the next tick.
        d.save(
            update_fields=[
                "attempt_count",
                "status",
                "delivered_at",
                "last_error",
                "scheduled_for",
            ]
        )
