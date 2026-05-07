"""Seed an isolated user + many orders for the bench harness.

Idempotent. Creates ``bench@example.com`` (password ``bench-password-123``)
with a Subscription and ``orders_count`` SCHEDULED orders. The bench
workload exercises read+mutation endpoints against this user, leaving the
demo user untouched.
"""
from __future__ import annotations

from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from apps.orders.models import Order, OrderStatus
from apps.plans.models import (
    BillingCycle,
    Plan,
    PlanTier,
    Subscription,
    SubscriptionStatus,
)

User = get_user_model()


class Command(BaseCommand):
    help = "Seed bench@example.com with N scheduled orders for the load harness"

    def add_arguments(self, parser):
        parser.add_argument("--orders", type=int, default=50)

    @transaction.atomic
    def handle(self, *args, **options):
        orders_count = options["orders"]
        plan, _ = Plan.objects.get_or_create(
            tier=PlanTier.STANDARD,
            defaults={
                "name": "Standard",
                "price_cents": 1999,
                "billing_cycle": BillingCycle.MONTHLY,
                "features": ["bench"],
                "is_active": True,
            },
        )
        user, created = User.objects.get_or_create(
            email="bench@example.com",
            defaults={"username": "bench", "first_name": "Bench", "last_name": "User"},
        )
        if created:
            user.set_password("bench-password-123")
            user.save()
        else:
            # Always reset password so the bench is reproducible after manual edits.
            user.set_password("bench-password-123")
            user.save(update_fields=["password"])

        sub, _ = Subscription.objects.get_or_create(
            user=user,
            defaults={
                "plan": plan,
                "status": SubscriptionStatus.ACTIVE,
                "started_at": timezone.now() - timedelta(days=30),
                "current_period_end": timezone.now() + timedelta(days=15),
            },
        )

        # Reset orders to SCHEDULED state and ensure exactly ``orders_count`` exist.
        Order.objects.filter(subscription=sub).delete()
        Order.objects.bulk_create(
            [
                Order(
                    subscription=sub,
                    status=OrderStatus.SCHEDULED,
                    scheduled_for=timezone.now() + timedelta(days=7 + i),
                    total_cents=plan.price_cents,
                )
                for i in range(orders_count)
            ]
        )

        self.stdout.write(
            self.style.SUCCESS(f"Bench user ready with {orders_count} scheduled orders")
        )
