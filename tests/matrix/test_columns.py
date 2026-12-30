"""Tests that C01 and F5 render in a separate 'never confirmation' group (T043, ADR-0012)."""

from __future__ import annotations

from datetime import UTC, datetime

from lab.matrix import render_compatibility_markdown
from lab.records import RunRecord, RunSource, Transport, Verdict


def test_c01_and_f5_are_in_separate_never_confirmation_section() -> None:
    rec = RunRecord(
        run_id="RUN_C01_1",
        date=datetime(2026, 12, 30, 12, 0, 0, tzinfo=UTC),
        case_id="C01",
        client="inspector",
        surface="web",
        os="linux",
        transport=Transport.HTTP,
        protocol_version="2026-07-28",
        source=RunSource.RUN,
        derived_verdict=Verdict.NOT_DECLARED,
        verdict=Verdict.NOT_DECLARED,
        notes="",
    )
    md = render_compatibility_markdown([rec])

    # Elicitation section must NOT contain C01 or F5 columns in its header
    assert "## Elicitation (MRTR / Legacy)" in md
    assert "## Model Answers — Never Human Confirmation" in md
    assert "## Human-Facing Fallbacks (F1–F4)" in md

    sections = md.split("## ")
    elicit_sec = next(s for s in sections if s.startswith("Elicitation"))
    model_sec = next(s for s in sections if s.startswith("Model Answers"))
    fallback_sec = next(s for s in sections if s.startswith("Human-Facing Fallbacks"))

    elicit_header = next(line for line in elicit_sec.splitlines() if line.startswith("| Client"))
    assert "E01" in elicit_header and "E08" in elicit_header
    assert "C01" not in elicit_header and "F5" not in elicit_header

    model_header = next(line for line in model_sec.splitlines() if line.startswith("| Client"))
    assert "C01" in model_header and "F5" in model_header
    assert "never count as human confirmation" in model_sec.lower()

    fallback_header = next(
        line for line in fallback_sec.splitlines() if line.startswith("| Client")
    )
    assert "F1" in fallback_header and "F4" in fallback_header
    assert "F5" not in fallback_header
