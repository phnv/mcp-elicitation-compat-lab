"""Tests for verdict derivation and parent collapse (ADR-0006, ADR-0011, ADR-0012)."""

from __future__ import annotations

from lab.cases import get_case
from lab.records import Action, RunSource, StagedObservation, Transport, Verdict
from lab.verdict import collapse_parent_verdict, derive_verdict


def _obs(**overrides: object) -> StagedObservation:
    base: dict[str, object] = {
        "case_id": "E01_code",
        "client_name": "inspector",
        "protocol_version": "2026-07-28",
        "transport": Transport.HTTP,
        "declared_capabilities": {"elicitation": {"form": {}}},
        "request_sent": True,
        "action": Action.ACCEPT,
        "content_valid": True,
        "code_matched": True,
        "elapsed_ms": 100,
        "error": None,
        "rounds": 1,
    }
    base.update(overrides)
    return StagedObservation.model_validate(base)


def test_elicitation_verdicts() -> None:
    e01_code = get_case("E01_code")
    assert derive_verdict(e01_code, _obs(), ui_rendered=True) is Verdict.WORKS
    # No elicitation capability -> not_declared
    assert (
        derive_verdict(
            e01_code,
            _obs(declared_capabilities={}, request_sent=False, action=Action.NONE),
            ui_rendered=False,
        )
        is Verdict.NOT_DECLARED
    )
    # Wrong human code -> declared_but_broken
    assert derive_verdict(e01_code, _obs(code_matched=False), ui_rendered=True) is (
        Verdict.DECLARED_BUT_BROKEN
    )
    # UI did not render -> declared_but_broken
    assert derive_verdict(e01_code, _obs(), ui_rendered=False) is Verdict.DECLARED_BUT_BROKEN


def test_requested_decline_and_cancel_count_as_works() -> None:
    e04_decline = get_case("E04_decline")
    e04_cancel = get_case("E04_cancel")
    assert (
        derive_verdict(
            e04_decline,
            _obs(case_id="E04_decline", action=Action.DECLINE, content_valid=None),
            ui_rendered=True,
        )
        is Verdict.WORKS
    )
    assert (
        derive_verdict(
            e04_cancel,
            _obs(case_id="E04_cancel", action=Action.CANCEL, content_valid=None),
            ui_rendered=True,
        )
        is Verdict.WORKS
    )
    # Wrong action on decline case -> declared_but_broken
    assert (
        derive_verdict(
            e04_decline,
            _obs(case_id="E04_decline", action=Action.CANCEL),
            ui_rendered=True,
        )
        is Verdict.DECLARED_BUT_BROKEN
    )


def test_c01_and_fallback_verdicts() -> None:
    c01 = get_case("C01")
    assert (
        derive_verdict(
            c01,
            _obs(
                case_id="C01",
                declared_capabilities={},
                model_capability_seen=None,
                request_sent=False,
                action=Action.NONE,
            ),
        )
        is Verdict.NOT_DECLARED
    )
    assert (
        derive_verdict(
            c01,
            _obs(
                case_id="C01",
                model_capability_seen={"sampling": {}},
                request_sent=True,
                action=Action.ACCEPT,
                content_valid=True,
            ),
        )
        is Verdict.WORKS
    )
    f1 = get_case("F1")
    assert (
        derive_verdict(
            f1,
            _obs(case_id="F1", declared_capabilities={}, request_sent=False, action=Action.ACCEPT),
            ui_rendered=True,
            human_answered=False,
            fallback_skipped_person=True,
        )
        is Verdict.WORKS
    )


def test_nothing_reached_and_hang_derive_broken() -> None:
    e01 = get_case("E01_pure")
    assert derive_verdict(e01, None, source=RunSource.NOTHING_REACHED) is (
        Verdict.DECLARED_BUT_BROKEN
    )
    assert derive_verdict(e01, None, source=RunSource.HANG) is Verdict.DECLARED_BUT_BROKEN


def test_parent_collapse_handles_partial() -> None:
    assert collapse_parent_verdict([Verdict.UNTESTED, Verdict.UNTESTED]) is Verdict.UNTESTED
    assert collapse_parent_verdict([Verdict.WORKS, Verdict.WORKS]) is Verdict.WORKS
    assert collapse_parent_verdict([Verdict.WORKS, Verdict.DECLARED_BUT_BROKEN]) is Verdict.PARTIAL
    assert collapse_parent_verdict([Verdict.WORKS, Verdict.UNTESTED]) is Verdict.PARTIAL
    assert collapse_parent_verdict([Verdict.NOT_DECLARED, Verdict.NOT_DECLARED]) is (
        Verdict.NOT_DECLARED
    )
