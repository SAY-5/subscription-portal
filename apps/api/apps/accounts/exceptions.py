"""Standard error envelope for all API responses."""
from __future__ import annotations

from typing import Any

from rest_framework.exceptions import APIException
from rest_framework.response import Response
from rest_framework.views import exception_handler

from .middleware import get_request_id

# Error codes are stable string identifiers clients can branch on.
ERROR_CODES = {
    "validation_error": (False, 400),
    "authentication_failed": (False, 401),
    "permission_denied": (False, 403),
    "not_found": (False, 404),
    "method_not_allowed": (False, 405),
    "conflict": (True, 409),
    "throttled": (True, 429),
    "internal_error": (True, 500),
}


def _classify(exc: APIException) -> tuple[str, bool]:
    """Map a DRF exception to (code, retryable)."""
    default_code = getattr(exc, "default_code", None) or "internal_error"
    code = str(default_code)
    retryable = ERROR_CODES.get(code, (False, 500))[0]
    return code, retryable


def error_envelope_handler(exc: Exception, context: dict[str, Any]) -> Response | None:
    """Wrap DRF errors in a stable {code, message, retryable, request_id} envelope."""
    response = exception_handler(exc, context)
    if response is None:
        return None

    if isinstance(exc, APIException):
        code, retryable = _classify(exc)
    else:
        code, retryable = "internal_error", True

    detail = response.data
    if isinstance(detail, dict) and "detail" in detail:
        message = str(detail["detail"])
        fields = None
    elif isinstance(detail, dict):
        message = "Validation failed"
        fields = detail
    elif isinstance(detail, list):
        message = "; ".join(str(item) for item in detail)
        fields = None
    else:
        message = str(detail)
        fields = None

    envelope: dict[str, Any] = {
        "code": code,
        "message": message,
        "retryable": retryable,
        "request_id": get_request_id(),
    }
    if fields:
        envelope["fields"] = fields

    response.data = envelope
    return response
