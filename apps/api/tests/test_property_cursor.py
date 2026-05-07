"""Round-trip property tests for the (timestamp, id) cursor codec."""
from __future__ import annotations

from datetime import UTC, datetime

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from apps.orders.cursor import (
    Cursor,
    CursorDecodeError,
    decode_cursor,
    encode_cursor,
)

_TIMESTAMPS = st.datetimes(
    min_value=datetime(1970, 1, 1),
    max_value=datetime(2100, 1, 1),
    timezones=st.just(UTC),
)
_IDS = st.integers(min_value=0, max_value=2**63 - 1)


@given(ts=_TIMESTAMPS, row_id=_IDS)
@settings(max_examples=300, deadline=None)
def test_cursor_round_trips(ts, row_id):
    token = encode_cursor(ts, row_id)
    decoded = decode_cursor(token)
    assert decoded == Cursor(timestamp=ts, id=row_id)


@given(ts=_TIMESTAMPS, row_id=_IDS)
@settings(max_examples=200, deadline=None)
def test_cursor_token_is_url_safe(ts, row_id):
    token = encode_cursor(ts, row_id)
    # base64url chars only — no padding, no '+' or '/' or whitespace.
    assert all(c.isalnum() or c in "-_" for c in token), token


@given(ts=_TIMESTAMPS, row_id=_IDS)
@settings(max_examples=100, deadline=None)
def test_encoding_is_deterministic(ts, row_id):
    assert encode_cursor(ts, row_id) == encode_cursor(ts, row_id)


def test_decode_rejects_garbage():
    with pytest.raises(CursorDecodeError):
        decode_cursor("not!!base64!!at!!all")


def test_decode_rejects_empty():
    with pytest.raises(CursorDecodeError):
        decode_cursor("")


def test_encode_rejects_negative_id():
    with pytest.raises(ValueError, match="non-negative"):
        encode_cursor(datetime(2026, 1, 1, tzinfo=UTC), -1)


def test_naive_timestamp_treated_as_utc():
    naive = datetime(2026, 1, 1, 12, 0, 0)
    aware = naive.replace(tzinfo=UTC)
    assert encode_cursor(naive, 7) == encode_cursor(aware, 7)
