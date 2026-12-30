"""HMAC-signed MRTR requestState helper with anti-replay protection (ADR-0001).

Used inside the SDK's `RequestStateBoundary` envelope so that even after wire
unsealing, each state token carries an authenticated case_id, run_id, monotonic
round number, and single-use nonce.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
from typing import Any


class InvalidStateError(ValueError):
    """Raised when a requestState payload is malformed, tampered, mismatched, or replayed."""


def _b64_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).decode("ascii").rstrip("=")


def _b64_decode(text: str) -> bytes:
    padding = "=" * (-len(text) % 4)
    try:
        return base64.urlsafe_b64decode(text + padding)
    except Exception as exc:
        raise InvalidStateError("Malformed base64 requestState") from exc


def mint_state(
    key: bytes,
    *,
    case_id: str,
    run_id: str,
    round_num: int,
    started_mono: float = 0.0,
    extra: dict[str, Any] | None = None,
) -> tuple[str, str]:
    """Mint an HMAC-SHA256 signed state string and return `(token, nonce)`."""
    nonce = secrets.token_urlsafe(16)
    payload = {
        "case_id": case_id,
        "run_id": run_id,
        "round": round_num,
        "nonce": nonce,
        "started_mono": started_mono,
        "extra": extra or {},
    }
    raw = json.dumps(payload, separators=(",", ":"), sort_keys=True).encode("utf-8")
    sig = hmac.new(key, raw, hashlib.sha256).digest()
    token = f"{_b64_encode(raw)}.{_b64_encode(sig)}"
    return token, nonce


def verify_state(
    key: bytes,
    token: str,
    *,
    expected_case_id: str,
    consumed_nonces: set[str],
    expected_round: int | None = None,
) -> dict[str, Any]:
    """Verify HMAC signature, case_id, optional round number, and replay status."""
    parts = token.split(".")
    if len(parts) != 2:
        raise InvalidStateError("Malformed requestState format")
    raw = _b64_decode(parts[0])
    sig = _b64_decode(parts[1])
    expected_sig = hmac.new(key, raw, hashlib.sha256).digest()
    if not hmac.compare_digest(sig, expected_sig):
        raise InvalidStateError("requestState signature mismatch")

    try:
        payload = json.loads(raw.decode("utf-8"))
    except Exception as exc:
        raise InvalidStateError("requestState payload is not valid JSON") from exc

    if not isinstance(payload, dict):
        raise InvalidStateError("requestState payload must be an object")

    if payload.get("case_id") != expected_case_id:
        raise InvalidStateError("requestState case_id mismatch")

    round_num = payload.get("round")
    if not isinstance(round_num, int) or round_num < 1:
        raise InvalidStateError("requestState invalid round")
    if expected_round is not None and round_num != expected_round:
        raise InvalidStateError("requestState round mismatch")

    nonce = payload.get("nonce")
    if not isinstance(nonce, str) or not nonce:
        raise InvalidStateError("requestState missing nonce")
    if nonce in consumed_nonces:
        raise InvalidStateError("requestState replay detected")

    return payload
