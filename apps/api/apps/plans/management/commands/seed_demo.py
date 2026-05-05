"""Seed plans + a demo user with subscription, delivery prefs, orders."""
from __future__ import annotations

from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from apps.delivery.models import DeliveryFrequency, DeliveryPreference
from apps.orders.models import Order, OrderStatus
from apps.payments.models import CardBrand, PaymentMethod
from apps.plans.models import (
    BillingCycle,
    Plan,
    PlanTier,
    Subscription,
    SubscriptionStatus,
)

User = get_user_model()


PLANS = [
    {
        "name": "Basic",
        "tier": PlanTier.BASIC,
        "price_cents": 999,
        "billing_cycle": BillingCycle.MONTHLY,
        "features": ["1 delivery / month", "Standard support"],
    },
    {
        "name": "Standard",
        "tier": PlanTier.STANDARD,
        "price_cents": 1999,
        "billing_cycle": BillingCycle.MONTHLY,
        "features": ["2 deliveries / month", "Priority support", "Skip up to 2 orders / quarter"],
    },
    {
        "name": "Premium",
        "tier": PlanTier.PREMIUM,
        "price_cents": 3999,
        "billing_cycle": BillingCycle.MONTHLY,
        "features": [
            "Weekly delivery",
            "Priority support",
            "Reschedule any order",
            "Free returns",
        ],
    },
]


class Command(BaseCommand):
    help = "Seed plans and a demo user with subscription, delivery prefs, and orders"

    @transaction.atomic
    def handle(self, *args, **options) -> None:
        for spec in PLANS:
            Plan.objects.update_or_create(
                tier=spec["tier"],
                defaults={
                    "name": spec["name"],
                    "price_cents": spec["price_cents"],
                    "billing_cycle": spec["billing_cycle"],
                    "features": spec["features"],
                    "is_active": True,
                },
            )
        self.stdout.write(self.style.SUCCESS(f"Seeded {len(PLANS)} plans"))

        demo, created = User.objects.get_or_create(
            email="demo@example.com",
            defaults={"username": "demo", "first_name": "Demo", "last_name": "User"},
        )
        if created:
            demo.set_password("demo-password-123")
            demo.save()
            self.stdout.write(self.style.SUCCESS("Created demo user demo@example.com"))

        plan = Plan.objects.get(tier=PlanTier.STANDARD)
        sub, _ = Subscription.objects.get_or_create(
            user=demo,
            defaults={
                "plan": plan,
                "status": SubscriptionStatus.ACTIVE,
                "started_at": timezone.now() - timedelta(days=30),
                "current_period_end": timezone.now() + timedelta(days=15),
            },
        )

        DeliveryPreference.objects.get_or_create(
            subscription=sub,
            defaults={
                "frequency": DeliveryFrequency.MONTHLY,
                "preferred_dow": 2,
                "address": {
                    "line1": "742 Evergreen Terrace",
                    "line2": "",
                    "city": "Springfield",
                    "region": "IL",
                    "postal_code": "62704",
                    "country": "US",
                },
            },
        )

        # Three upcoming orders, one in the past for context.
        seeds = [
            (timezone.now() - timedelta(days=10), OrderStatus.SHIPPED),
            (timezone.now() + timedelta(days=7), OrderStatus.SCHEDULED),
            (timezone.now() + timedelta(days=37), OrderStatus.SCHEDULED),
            (timezone.now() + timedelta(days=67), OrderStatus.SCHEDULED),
        ]
        for scheduled_for, status in seeds:
            Order.objects.get_or_create(
                subscription=sub,
                scheduled_for=scheduled_for,
                defaults={"status": status, "total_cents": plan.price_cents},
            )

        PaymentMethod.objects.get_or_create(
            user=demo,
            provider_token="tok_fake_demo_default",
            defaults={
                "provider": "fake",
                "brand": CardBrand.VISA,
                "last4": "4242",
                "is_default": True,
            },
        )

        self.stdout.write(self.style.SUCCESS("Seed complete"))
