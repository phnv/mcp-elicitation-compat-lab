"""Qualification rules for file-write confirmation (ADR-0007, ADR-0008, ADR-0012).

Only a person's answer counts as confirmation for file writes.
"""

from __future__ import annotations

from confirm_patterns.models import Method


def qualifies_for_write(
    method: Method,
    *,
    client_forces_approval: bool = False,
    model_has_http_tools: bool = True,
) -> bool:
    """Return True iff `method` guarantees a human answer under the given client conditions.

    - ELICITATION / FORM_URL -> True (human UI round trip).
    - PREVIEW_COMMIT -> True only when `client_forces_approval` is True.
    - CONFIRM_LINK -> True only when `model_has_http_tools` is False.
    - CLIENT_APPROVAL -> True only when `client_forces_approval` is True.
    - MODEL_RELAY (F1) / MODEL_REQUEST (C01) / INSTRUCTED_ACTION (F5) -> always False.
    """
    if method in (Method.ELICITATION, Method.FORM_URL):
        return True
    if method in (Method.PREVIEW_COMMIT, Method.CLIENT_APPROVAL):
        return client_forces_approval
    if method is Method.CONFIRM_LINK:
        return not model_has_http_tools
    if method in (Method.MODEL_RELAY, Method.MODEL_REQUEST, Method.INSTRUCTED_ACTION):
        return False
    return False
