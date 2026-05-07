"""URL-safe cursor encoder/decoder for (timestamp, id) pairs.

DRF ships its own ``CursorPagination`` encoder, but a small explicit codec
is useful for callers that need to round-trip a cursor without going through
the paginator (for example: webhook delivery cursors, admin tools, tests).

Format:
    base64url(   "<iso8601>|<id>"   )

The pipe separator can never appear inside ISO-8601 nor inside an integer
representation, so the decode is unambiguous.
"""
from __future__ import annotations

import base64
from datetime import UTC, datetime
from typing import NamedTuple


class CursorDecodeError(ValueError):
    """Raised when a cursor string cannot be decoded."""


class Cursor(NamedTuple):
    timestamp: datetime
    id: int


def encode_cursor(timestamp: datetime, row_id: int) -> str:
    if not isinstance(row_id, int) or row_id < 0:
        raise ValueError("row_id must be a non-negative int")
    if timestamp.tzinfo is None:
        # Treat naive datetimes as UTC so encode(decode(x)) == x for naive inputs.
        timestamp = timestamp.replace(tzinfo=UTC)
    raw = f"{timestamp.isoformat()}|{row_id}".encode()
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def decode_cursor(token: str) -> Cursor:
    if not token:
        raise CursorDecodeError("empty cursor")
    padding = "=" * (-len(token) % 4)
    try:
        raw = base64.urlsafe_b64decode(token + padding).decode("utf-8")
    except (ValueError, UnicodeDecodeError) as exc:
        raise CursorDecodeError(f"undecodable cursor: {exc}") from exc
    if "|" not in raw:
        raise CursorDecodeError("cursor missing separator")
    ts_str, _, id_str = raw.rpartition("|")
    try:
        ts = datetime.fromisoformat(ts_str)
        row_id = int(id_str)
    except ValueError as exc:
        raise CursorDecodeError(f"malformed cursor parts: {exc}") from exc
    if row_id < 0:
        raise CursorDecodeError("row_id must be non-negative")
    return Cursor(timestamp=ts, id=row_id)
