"""Order state-machine — pure helpers used by the views and property tests.

Keeping the legality check in a small pure function (rather than only inside
a view) means we can property-test every (status, transition) pair without
spinning up Django request machinery.
"""
from __future__ import annotations

from .models import OrderStatus

# Customer-initiated actions exposed by /api/me/orders/{id}/{action}.
CUSTOMER_TRANSITIONS = ("skip", "reschedule")

# Allowed source states for each customer transition.
ALLOWED_SOURCE_STATES: dict[str, frozenset[str]] = {
    "skip": frozenset({OrderStatus.SCHEDULED}),
    "reschedule": frozenset({OrderStatus.SCHEDULED}),
}


def is_transition_allowed(current_status: str, transition: str) -> bool:
    """Return True iff ``transition`` is legal from ``current_status``.

    ``transition`` must be one of CUSTOMER_TRANSITIONS; unknown transitions
    return False rather than raising so callers can use this defensively.
    """
    if transition not in ALLOWED_SOURCE_STATES:
        return False
    return current_status in ALLOWED_SOURCE_STATES[transition]
