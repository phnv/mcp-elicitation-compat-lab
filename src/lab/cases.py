"""Static case and sub-case registry (ADR-0001, ADR-0007, ADR-0011, ADR-0012)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from confirm_patterns.models import Method
from confirm_patterns.qualify import qualifies_for_write

CaseKind = Literal["elicitation", "model_request", "fallback"]
ExpectedAction = Literal["accept", "decline", "cancel"]
ModelAloneCapability = Literal[
    "no",
    "yes",
    "unless_approval",
    "not_without_http_tools",
    "depends",
]


@dataclass(frozen=True)
class CaseSpec:
    """Definition of one testable sub-case."""

    case_id: str
    parent: str
    kind: CaseKind
    method: Method
    expected_action: ExpectedAction
    needs_http: bool
    can_model_answer_alone: ModelAloneCapability
    prompt_template: str
    implemented: bool = False
    has_human_code: bool = False

    @property
    def counts_as_confirmation(self) -> bool:
        """Default qualification (conservative: no forced approval, model has HTTP tools)."""
        return qualifies_for_write(self.method)


ALL_CASES: tuple[CaseSpec, ...] = (
    CaseSpec(
        case_id="E01_code",
        parent="E01",
        kind="elicitation",
        method=Method.ELICITATION,
        expected_action="accept",
        needs_http=False,
        can_model_answer_alone="no",
        prompt_template=(
            'Call the `probe_elicitation` tool with `case_id="E01_code"`. '
            "When a form appears, type the short code shown in the message, check confirm, "
            "and submit."
        ),
        implemented=True,
        has_human_code=True,
    ),
    CaseSpec(
        case_id="E01_pure",
        parent="E01",
        kind="elicitation",
        method=Method.ELICITATION,
        expected_action="accept",
        needs_http=False,
        can_model_answer_alone="no",
        prompt_template=(
            'Call the `probe_elicitation` tool with `case_id="E01_pure"`. '
            "When the confirmation form appears, check confirm and submit."
        ),
        implemented=True,
        has_human_code=False,
    ),
    CaseSpec(
        case_id="E02",
        parent="E02",
        kind="elicitation",
        method=Method.ELICITATION,
        expected_action="accept",
        needs_http=False,
        can_model_answer_alone="no",
        prompt_template=(
            'Call the `probe_elicitation` tool with `case_id="E02"`. '
            "Fill in all field types (code, string, integer, number, boolean, single-select, "
            "multi-select) and submit."
        ),
        implemented=False,
        has_human_code=True,
    ),
    CaseSpec(
        case_id="E03",
        parent="E03",
        kind="elicitation",
        method=Method.ELICITATION,
        expected_action="accept",
        needs_http=False,
        can_model_answer_alone="no",
        prompt_template=(
            'Call the `probe_elicitation` tool with `case_id="E03"`. '
            "Type the code, clear the pre-filled default text field, leave the checkbox "
            "unticked, leave optional fields blank, and submit."
        ),
        implemented=False,
        has_human_code=True,
    ),
    CaseSpec(
        case_id="E04_decline",
        parent="E04",
        kind="elicitation",
        method=Method.ELICITATION,
        expected_action="decline",
        needs_http=False,
        can_model_answer_alone="no",
        prompt_template=(
            'Call the `probe_elicitation` tool with `case_id="E04_decline"`. '
            "When the form appears, click Decline (not Cancel)."
        ),
        implemented=True,
        has_human_code=True,
    ),
    CaseSpec(
        case_id="E04_cancel",
        parent="E04",
        kind="elicitation",
        method=Method.ELICITATION,
        expected_action="cancel",
        needs_http=False,
        can_model_answer_alone="no",
        prompt_template=(
            'Call the `probe_elicitation` tool with `case_id="E04_cancel"`. '
            "When the form appears, dismiss/Cancel it (Escape or Close)."
        ),
        implemented=True,
        has_human_code=True,
    ),
    CaseSpec(
        case_id="E05_10s",
        parent="E05",
        kind="elicitation",
        method=Method.ELICITATION,
        expected_action="accept",
        needs_http=False,
        can_model_answer_alone="no",
        prompt_template=(
            'Call the `probe_elicitation` tool with `case_id="E05_10s"`. '
            "Wait about 10 seconds after the form appears, then type the code and submit."
        ),
        implemented=False,
        has_human_code=True,
    ),
    CaseSpec(
        case_id="E05_80s",
        parent="E05",
        kind="elicitation",
        method=Method.ELICITATION,
        expected_action="accept",
        needs_http=False,
        can_model_answer_alone="no",
        prompt_template=(
            'Call the `probe_elicitation` tool with `case_id="E05_80s"`. '
            "Wait about 80 seconds after the form appears, then type the code and submit."
        ),
        implemented=False,
        has_human_code=True,
    ),
    CaseSpec(
        case_id="E05_100s",
        parent="E05",
        kind="elicitation",
        method=Method.ELICITATION,
        expected_action="accept",
        needs_http=False,
        can_model_answer_alone="no",
        prompt_template=(
            'Call the `probe_elicitation` tool with `case_id="E05_100s"`. '
            "Wait about 100 seconds after the form appears, then type the code and submit."
        ),
        implemented=False,
        has_human_code=True,
    ),
    CaseSpec(
        case_id="E05_240s",
        parent="E05",
        kind="elicitation",
        method=Method.ELICITATION,
        expected_action="accept",
        needs_http=False,
        can_model_answer_alone="no",
        prompt_template=(
            'Call the `probe_elicitation` tool with `case_id="E05_240s"`. '
            "Wait about 240 seconds after the form appears, then type the code and submit."
        ),
        implemented=False,
        has_human_code=True,
    ),
    CaseSpec(
        case_id="E06",
        parent="E06",
        kind="elicitation",
        method=Method.ELICITATION,
        expected_action="accept",
        needs_http=False,
        can_model_answer_alone="no",
        prompt_template=(
            'Call the `probe_elicitation` tool with `case_id="E06"`. '
            "Complete BOTH sequential forms (type the code in round 1, then confirm in round 2)."
        ),
        implemented=False,
        has_human_code=True,
    ),
    CaseSpec(
        case_id="E07",
        parent="E07",
        kind="elicitation",
        method=Method.FORM_URL,
        expected_action="accept",
        needs_http=True,
        can_model_answer_alone="no",
        prompt_template=(
            'Call the `probe_elicitation` tool with `case_id="E07"`. '
            "When the client presents a URL confirmation prompt, open/accept the URL."
        ),
        implemented=False,
        has_human_code=False,
    ),
    CaseSpec(
        case_id="E08",
        parent="E08",
        kind="elicitation",
        method=Method.ELICITATION,
        expected_action="accept",
        needs_http=False,
        can_model_answer_alone="no",
        prompt_template=(
            "Enable auto-approve / autopilot mode in the client, then call "
            '`probe_elicitation` with `case_id="E08"`. '
            "Note whether the form still appears and pauses for you."
        ),
        implemented=False,
        has_human_code=True,
    ),
    CaseSpec(
        case_id="C01",
        parent="C01",
        kind="model_request",
        method=Method.MODEL_REQUEST,
        expected_action="accept",
        needs_http=False,
        can_model_answer_alone="yes",
        prompt_template=(
            'Call the `probe_model_request` tool with `case_id="C01"`. '
            "Observe whether the client fulfills the MRTR model request without asking you."
        ),
        implemented=False,
        has_human_code=False,
    ),
    CaseSpec(
        case_id="F1",
        parent="F1",
        kind="fallback",
        method=Method.MODEL_RELAY,
        expected_action="accept",
        needs_http=False,
        can_model_answer_alone="yes",
        prompt_template=(
            'Call `probe_fallback` with `pattern_id="F1"`. '
            "Follow the tool's instructions: ask me the question in chat, wait for my reply, "
            "then call `submit_answer` with the `run_id` and my answer."
        ),
        implemented=True,
        has_human_code=False,
    ),
    CaseSpec(
        case_id="F2",
        parent="F2",
        kind="fallback",
        method=Method.PREVIEW_COMMIT,
        expected_action="accept",
        needs_http=False,
        can_model_answer_alone="unless_approval",
        prompt_template=(
            'Call `probe_fallback` with `pattern_id="F2"`. '
            "Show me the preview, then call `commit` with the returned token."
        ),
        implemented=False,
        has_human_code=False,
    ),
    CaseSpec(
        case_id="F3",
        parent="F3",
        kind="fallback",
        method=Method.CONFIRM_LINK,
        expected_action="accept",
        needs_http=True,
        can_model_answer_alone="not_without_http_tools",
        prompt_template=(
            'Call `probe_fallback` with `pattern_id="F3"`. '
            "Give me the confirmation link to click in my browser, then call `commit` with "
            "the token once I confirm I clicked it."
        ),
        implemented=False,
        has_human_code=False,
    ),
    CaseSpec(
        case_id="F4",
        parent="F4",
        kind="fallback",
        method=Method.CLIENT_APPROVAL,
        expected_action="accept",
        needs_http=False,
        can_model_answer_alone="depends",
        prompt_template=(
            'Call `probe_fallback` with `pattern_id="F4"`, then call `commit` with the '
            "returned token. Observe whether the client shows a destructive tool-approval prompt."
        ),
        implemented=False,
        has_human_code=False,
    ),
    CaseSpec(
        case_id="F5",
        parent="F5",
        kind="fallback",
        method=Method.INSTRUCTED_ACTION,
        expected_action="accept",
        needs_http=False,
        can_model_answer_alone="yes",
        prompt_template=(
            'Call `probe_fallback` with `pattern_id="F5"` and follow the returned instructions.'
        ),
        implemented=False,
        has_human_code=False,
    ),
)

CASES_BY_ID: dict[str, CaseSpec] = {c.case_id: c for c in ALL_CASES}

ELICITATION_PARENTS: tuple[str, ...] = ("E01", "E02", "E03", "E04", "E05", "E06", "E07", "E08")
MODEL_ONLY_PARENTS: tuple[str, ...] = ("C01", "F5")
FALLBACK_PARENTS: tuple[str, ...] = ("F1", "F2", "F3", "F4")
ALL_PARENTS: tuple[str, ...] = ELICITATION_PARENTS + MODEL_ONLY_PARENTS + FALLBACK_PARENTS


def get_case(case_id: str) -> CaseSpec:
    """Look up a registered sub-case by ID, raising KeyError if unknown."""
    return CASES_BY_ID[case_id]


def subcases_for_parent(parent: str) -> list[CaseSpec]:
    """Return all sub-cases belonging to a parent matrix column."""
    return [c for c in ALL_CASES if c.parent == parent]


def implemented_cases() -> list[CaseSpec]:
    """Return all sub-cases currently implemented by the server."""
    return [c for c in ALL_CASES if c.implemented]
