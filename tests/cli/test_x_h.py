"""Tests for `x` (nothing_reached) and `h` (hang) records (T035, FR-018, ADR-0011)."""

from __future__ import annotations

from lab.cases import get_case
from lab.cli.next import build_x_or_h_record
from lab.records import RunSource, Transport, Verdict


def test_x_record_has_null_server_fields_and_reason_in_notes() -> None:
    rec = build_x_or_h_record(
        get_case("E01_code"),
        source=RunSource.NOTHING_REACHED,
        client="inspector",
        surface="web",
        os_name="linux",
        model=None,
        transport=Transport.HTTP,
        protocol_version="2026-07-28",
        notes="Model refused to call probe_elicitation",
    )
    assert rec.source is RunSource.NOTHING_REACHED
    assert rec.derived_verdict is Verdict.DECLARED_BUT_BROKEN
    assert rec.verdict is Verdict.DECLARED_BUT_BROKEN
    assert rec.notes == "Model refused to call probe_elicitation"
    assert rec.request_sent is None
    assert rec.action is None
    assert rec.declared_capabilities is None
    assert rec.rounds is None
    assert rec.elapsed_ms is None


def test_h_record_supports_override_to_not_testable() -> None:
    rec = build_x_or_h_record(
        get_case("E04_decline"),
        source=RunSource.HANG,
        client="inspector",
        surface="web",
        os_name="linux",
        model=None,
        transport=Transport.HTTP,
        protocol_version="2026-07-28",
        notes="UI froze after 60s waiting for elicitation dialog",
        override_verdict=Verdict.NOT_TESTABLE,
        override_reason="Known Inspector bug blocking dialog render",
    )
    assert rec.source is RunSource.HANG
    assert rec.derived_verdict is Verdict.DECLARED_BUT_BROKEN
    assert rec.override_verdict is Verdict.NOT_TESTABLE
    assert rec.verdict is Verdict.NOT_TESTABLE
    assert rec.override_reason == "Known Inspector bug blocking dialog render"
