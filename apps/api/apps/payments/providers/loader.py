"""Resolve the configured PaymentProvider from settings."""
from __future__ import annotations

from django.conf import settings
from django.utils.module_loading import import_string

from . import PaymentProvider


def get_payment_provider() -> PaymentProvider:
    cls = import_string(settings.PAYMENT_PROVIDER)
    return cls()
