"""Property test for the 24-hour reschedule lead-time rule.

The view applies ``RescheduleSerializer.validate_scheduled_for`` which says:

  scheduled_for > now AND scheduled_for >= now + 24h

For random ``(now, scheduled_for)`` pairs we assert the validator's
verdict matches that exact predicate.
"""
from __future__ import annotations

from datetime import UTC, datetime, timedelta

from freezegun import freeze_time
from hypothesis import given, settings
from hypothesis import strategies as st
from rest_framework.exceptions import ValidationError

from apps.orders.serializers import MIN_RESCHEDULE_LEAD, RescheduleSerializer

# A bounded UTC datetime range keeps draws meaningful but doesn't deal with
# the ambient TZ database; reschedule logic is in UTC.
_BASE_NOW = datetime(2026, 1, 1, tzinfo=UTC)
_NOW_RANGE = st.datetimes(
    min_value=datetime(2025, 1, 1),
    max_value=datetime(2027, 1, 1),
    timezones=st.just(UTC),
)
# Offsets from -7d to +30d in seconds of resolution; covers past, edge, far-future.
_OFFSETS = st.integers(min_value=-7 * 86_400, max_value=30 * 86_400)


@given(now=_NOW_RANGE, offset_seconds=_OFFSETS)
@settings(max_examples=300, deadline=None)
def test_reschedule_validator_matches_24h_rule(now, offset_seconds):
    target = now + timedelta(seconds=offset_seconds)
    legal = (target > now) and (target >= now + MIN_RESCHEDULE_LEAD)

    with freeze_time(now):
        ser = RescheduleSerializer(data={"scheduled_for": target.isoformat()})
        if legal:
            assert ser.is_valid(), ser.errors
        else:
            assert not ser.is_valid()
            # The error must be on the scheduled_for field, not a generic one.
            assert "scheduled_for" in ser.errors


@given(now=_NOW_RANGE)
@settings(max_examples=50, deadline=None)
def test_exactly_24h_boundary_accepted(now):
    target = now + MIN_RESCHEDULE_LEAD
    with freeze_time(now):
        ser = RescheduleSerializer(data={"scheduled_for": target.isoformat()})
        assert ser.is_valid(), ser.errors


@given(now=_NOW_RANGE)
@settings(max_examples=50, deadline=None)
def test_one_second_under_24h_rejected(now):
    target = now + MIN_RESCHEDULE_LEAD - timedelta(seconds=1)
    with freeze_time(now):
        ser = RescheduleSerializer(data={"scheduled_for": target.isoformat()})
        assert not ser.is_valid()


def test_explicit_boundary_smoke():
    # A pinned smoke test so the reader sees the contract at a glance.
    import pytest

    with freeze_time(_BASE_NOW):
        ok = RescheduleSerializer(
            data={"scheduled_for": (_BASE_NOW + timedelta(hours=24)).isoformat()}
        )
        assert ok.is_valid()
        bad = RescheduleSerializer(
            data={"scheduled_for": (_BASE_NOW + timedelta(hours=23, minutes=59)).isoformat()}
        )
        assert not bad.is_valid()
        with pytest.raises(ValidationError) as exc_info:
            bad.is_valid(raise_exception=True)
        assert "scheduled_for" in exc_info.value.detail
