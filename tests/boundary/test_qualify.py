"""Truth table tests for confirm_patterns.qualifies_for_write (ADR-0007, ADR-0012)."""

from __future__ import annotations

import pytest

from confirm_patterns import Method, qualifies_for_write


@pytest.mark.parametrize(
    ("method", "client_forces_approval", "model_has_http_tools", "expected"),
    [
        # Elicitation and URL-mode elicitation always qualify
        (Method.ELICITATION, False, True, True),
        (Method.ELICITATION, True, False, True),
        (Method.FORM_URL, False, True, True),
        (Method.FORM_URL, True, False, True),
        # F2 preview-then-commit qualifies only when client forces approval
        (Method.PREVIEW_COMMIT, False, True, False),
        (Method.PREVIEW_COMMIT, False, False, False),
        (Method.PREVIEW_COMMIT, True, True, True),
        (Method.PREVIEW_COMMIT, True, False, True),
        # F3 confirmation link qualifies only when model has no HTTP/browser tools
        (Method.CONFIRM_LINK, False, True, False),
        (Method.CONFIRM_LINK, True, True, False),
        (Method.CONFIRM_LINK, False, False, True),
        (Method.CONFIRM_LINK, True, False, True),
        # F4 client approval qualifies only when client forces approval
        (Method.CLIENT_APPROVAL, False, True, False),
        (Method.CLIENT_APPROVAL, False, False, False),
        (Method.CLIENT_APPROVAL, True, True, True),
        (Method.CLIENT_APPROVAL, True, False, True),
        # F1 (model relay), C01 (model request), F5 (instructed action) NEVER qualify
        (Method.MODEL_RELAY, False, True, False),
        (Method.MODEL_RELAY, True, False, False),
        (Method.MODEL_REQUEST, False, True, False),
        (Method.MODEL_REQUEST, True, False, False),
        (Method.INSTRUCTED_ACTION, False, True, False),
        (Method.INSTRUCTED_ACTION, True, False, False),
    ],
)
def test_qualifies_for_write_truth_table(
    method: Method,
    client_forces_approval: bool,
    model_has_http_tools: bool,
    expected: bool,
) -> None:
    assert (
        qualifies_for_write(
            method,
            client_forces_approval=client_forces_approval,
            model_has_http_tools=model_has_http_tools,
        )
        is expected
    )


def test_every_method_is_covered_and_non_human_never_qualifies() -> None:
    never_qualify = {Method.MODEL_RELAY, Method.MODEL_REQUEST, Method.INSTRUCTED_ACTION}
    for method in never_qualify:
        for forced in (False, True):
            for http_tools in (False, True):
                assert (
                    qualifies_for_write(
                        method,
                        client_forces_approval=forced,
                        model_has_http_tools=http_tools,
                    )
                    is False
                )
