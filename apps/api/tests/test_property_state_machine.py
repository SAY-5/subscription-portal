"""Hypothesis property tests for the order state machine.

For every (current_status, transition) pair, the property holds:

  - if (current_status, transition) is in the allow-list, the transition is permitted
  - otherwise the transition is rejected

Statuses come from ``OrderStatus.values`` so adding a new state will
automatically expand the search space.
"""
from __future__ import annotations

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from apps.orders.models import OrderStatus
from apps.orders.state import (
    ALLOWED_SOURCE_STATES,
    CUSTOMER_TRANSITIONS,
    is_transition_allowed,
)

ALL_STATUSES = list(OrderStatus.values)


@given(
    status=st.sampled_from(ALL_STATUSES),
    transition=st.sampled_from(CUSTOMER_TRANSITIONS),
)
@settings(max_examples=200, deadline=None)
def test_legal_pairs_are_allowed_and_illegal_pairs_are_rejected(status, transition):
    expected = status in ALLOWED_SOURCE_STATES[transition]
    assert is_transition_allowed(status, transition) is expected


@given(unknown=st.text(min_size=1, max_size=20))
@settings(max_examples=100, deadline=None)
def test_unknown_transitions_are_always_rejected(unknown):
    if unknown in CUSTOMER_TRANSITIONS:
        return  # not really unknown; skip this draw
    for status in ALL_STATUSES:
        assert is_transition_allowed(status, unknown) is False


# Pinned, exhaustive matrix as a documentation belt-and-braces alongside the
# generative property: shipped/cancelled/skipped never permit any transition.
EXPECTED_MATRIX = {
    ("scheduled", "skip"): True,
    ("scheduled", "reschedule"): True,
    ("skipped", "skip"): False,
    ("skipped", "reschedule"): False,
    ("shipped", "skip"): False,
    ("shipped", "reschedule"): False,
    ("cancelled", "skip"): False,
    ("cancelled", "reschedule"): False,
}


@pytest.mark.parametrize(("status", "transition", "expected"), [
    (s, t, e) for (s, t), e in EXPECTED_MATRIX.items()
])
def test_pinned_state_machine_matrix(status, transition, expected):
    assert is_transition_allowed(status, transition) is expected
