"""Domain event hooks — turn Order state changes into webhook deliveries.

Pre-save snapshot + post-save dispatch is more reliable than a custom
status-changed signal because the views already do
``order.save(update_fields=...)``; we get the new status from the post-save
``instance`` and the prior status from the pre-save snapshot.
"""
from __future__ import annotations

from typing import Any

from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver

from apps.orders.models import Order, OrderStatus

from .dispatch import dispatch
from .models import WebhookEvent

# In-memory map of order id -> previous status. Populated in pre_save and
# read in post_save during the same request.
_PREV_STATUS: dict[int, str] = {}


@receiver(pre_save, sender=Order)
def _snapshot_prev_status(sender: Any, instance: Order, **kwargs) -> None:
    if instance.pk is None:
        return
    try:
        prev = Order.objects.only("status").get(pk=instance.pk)
    except Order.DoesNotExist:
        return
    _PREV_STATUS[instance.pk] = prev.status


@receiver(post_save, sender=Order)
def _dispatch_on_status_change(sender: Any, instance: Order, created: bool, **kwargs) -> None:
    if created:
        return
    prev = _PREV_STATUS.pop(instance.pk, None)
    if prev is None or prev == instance.status:
        return
    new_status = instance.status
    event_type: str | None
    if new_status == OrderStatus.SKIPPED:
        event_type = WebhookEvent.ORDER_SKIPPED
    elif new_status == OrderStatus.CANCELLED:
        event_type = WebhookEvent.ORDER_CANCELLED
    elif prev == OrderStatus.SCHEDULED and new_status == OrderStatus.SCHEDULED:
        # No status change but a reschedule still fires its own event — see
        # the orders view, which calls dispatch directly on reschedule.
        return
    else:
        return

    payload = {
        "order_id": instance.pk,
        "subscription_id": instance.subscription_id,
        "status": new_status,
        "scheduled_for": instance.scheduled_for.isoformat(),
        "total_cents": instance.total_cents,
    }
    dispatch(event_type, instance.subscription.user_id, payload)
