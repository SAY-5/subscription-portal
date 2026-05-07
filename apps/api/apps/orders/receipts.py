"""Per-order PDF receipt generation.

Two contracts the tests pin:

  1. The PDF is a valid PDF — starts with ``%PDF-`` magic bytes and ends
     with ``%%EOF``.
  2. The PDF is byte-identical across runs for the same input order. This
     is achieved by:
       - canvas ``invariant=1`` to suppress the random /ID
       - pinning ``SOURCE_DATE_EPOCH`` so the embedded CreationDate is fixed
       - using a deterministic transaction token derived from the order id
         via the FakePaymentProvider hash
       - never writing wall-clock time into the document body

Determinism is what lets the receipts URL be cacheable behind an immutable
signed URL — receivers who refetch get the exact same bytes.
"""
from __future__ import annotations

import hashlib
import hmac
import io
import os
from typing import TYPE_CHECKING

from django.conf import settings
from reportlab.lib.pagesizes import LETTER
from reportlab.pdfgen import canvas

if TYPE_CHECKING:
    from apps.orders.models import Order


# Pinned constants — changing these breaks PDF determinism, which the
# byte-stable hash test will flag.
#
# ``SOURCE_DATE_EPOCH`` is the de-facto standard env var ReportLab honours
# (alongside its ``invariant=1`` canvas flag) to suppress the wall-clock
# CreationDate and the random PDF /ID. We pin both so receipts hash-stable.
_PINNED_EPOCH = "1735689600"  # 2025-01-01T00:00:00Z
_PRODUCER = "subscription-portal/receipts"


def _deterministic_txn_token(order_id: int) -> str:
    """Mirror FakePaymentProvider's hash so receipts are reproducible."""
    digest = hashlib.sha256(f"order-{order_id}".encode()).hexdigest()
    return f"tok_fake_{digest[:16]}"


def render_receipt_pdf(order: Order) -> bytes:
    """Render the receipt for ``order`` and return the raw PDF bytes."""
    # Pin SOURCE_DATE_EPOCH for the duration of this call so ReportLab
    # writes a fixed CreationDate. The env var is consumed at canvas init.
    prev = os.environ.get("SOURCE_DATE_EPOCH")
    os.environ["SOURCE_DATE_EPOCH"] = _PINNED_EPOCH
    try:
        buf = io.BytesIO()
        c = canvas.Canvas(buf, pagesize=LETTER, invariant=1)

        # Pin metadata so the PDF is byte-stable across runs.
        c.setTitle(f"Receipt for order {order.id}")
        c.setAuthor("subscription-portal")
        c.setProducer(_PRODUCER)
        c.setCreator(_PRODUCER)

        # ---- Header ----
        c.setFont("Helvetica-Bold", 18)
        c.drawString(72, 720, "Subscription Portal")
        c.setFont("Helvetica", 12)
        c.drawString(72, 700, "Order receipt")

        # ---- Order details ----
        c.setFont("Helvetica-Bold", 11)
        c.drawString(72, 660, "Order")
        c.setFont("Helvetica", 11)
        c.drawString(180, 660, f"#{order.id}")

        c.setFont("Helvetica-Bold", 11)
        c.drawString(72, 640, "Date")
        c.setFont("Helvetica", 11)
        c.drawString(180, 640, order.scheduled_for.strftime("%Y-%m-%d"))

        c.setFont("Helvetica-Bold", 11)
        c.drawString(72, 620, "Status")
        c.setFont("Helvetica", 11)
        c.drawString(180, 620, order.status)

        # ---- Line items ----
        plan = order.subscription.plan
        c.setFont("Helvetica-Bold", 12)
        c.drawString(72, 580, "Item")
        c.drawString(420, 580, "Amount")
        c.line(72, 575, 540, 575)

        c.setFont("Helvetica", 11)
        c.drawString(72, 555, f"{plan.name} plan")
        c.drawRightString(540, 555, f"${order.total_cents / 100:.2f}")

        c.line(72, 525, 540, 525)
        c.setFont("Helvetica-Bold", 12)
        c.drawString(72, 505, "Total")
        c.drawRightString(540, 505, f"${order.total_cents / 100:.2f}")

        # ---- Footer ----
        c.setFont("Helvetica", 9)
        c.drawString(72, 100, f"Order ID: {order.id}")
        c.drawString(72, 88, f"Transaction: {_deterministic_txn_token(order.id)}")

        c.showPage()
        c.save()
        return buf.getvalue()
    finally:
        if prev is None:
            os.environ.pop("SOURCE_DATE_EPOCH", None)
        else:
            os.environ["SOURCE_DATE_EPOCH"] = prev


# ============================================================================
# Signed URL helpers
# ============================================================================

_SIGNING_KEY_SETTING = "RECEIPT_SIGNING_KEY"


def _signing_key() -> bytes:
    key = getattr(settings, _SIGNING_KEY_SETTING, None) or settings.SECRET_KEY
    return key.encode("utf-8")


def sign_receipt_url(order_id: int, expires_at: int) -> str:
    """Return a base64-free hex signature for ``(order_id, expires_at)``."""
    msg = f"{order_id}:{expires_at}".encode()
    return hmac.new(_signing_key(), msg, hashlib.sha256).hexdigest()


def verify_receipt_signature(order_id: int, expires_at: int, signature: str) -> bool:
    expected = sign_receipt_url(order_id, expires_at)
    return hmac.compare_digest(expected, signature)
