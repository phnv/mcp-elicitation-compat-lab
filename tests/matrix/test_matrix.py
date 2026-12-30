"""Tests for COMPATIBILITY.md row keys, latest-wins, collapse, and run-ID links (T042)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from lab.matrix import build_matrix_rows, render_compatibility_markdown
from lab.records import RunRecord, RunSource, Transport, Verdict


def _rec(
    *,
    run_id: str,
    case_id: str,
    verdict: Verdict,
    client: str = "Claude Code",
    surface: str = "terminal",
    transport: Transport = Transport.STDIO,
    protocol_version: str = "2026-07-28",
    offset_s: int = 0,
) -> RunRecord:
    return RunRecord(
        run_id=run_id,
        date=datetime(2026, 12, 30, 12, 0, 0, tzinfo=UTC) + timedelta(seconds=offset_s),
        case_id=case_id,
        client=client,
        surface=surface,
        os="linux",
        transport=transport,
        protocol_version=protocol_version,
        source=RunSource.RUN,
        derived_verdict=verdict,
        verdict=verdict,
        notes="not testable reason" if verdict is Verdict.NOT_TESTABLE else "",
    )


def test_matrix_row_key_latest_wins_partial_collapse_and_run_links() -> None:
    records = [
        # Row 1: Claude Code / terminal / stdio / 2026-07-28
        _rec(
            run_id="RUN_E01C_OLD",
            case_id="E01_code",
            verdict=Verdict.DECLARED_BUT_BROKEN,
            offset_s=1,
        ),
        # Newer E01_code overrides older -> latest wins
        _rec(run_id="RUN_E01C_NEW", case_id="E01_code", verdict=Verdict.WORKS, offset_s=2),
        # E01_pure failed -> E01 collapses to partial!
        _rec(
            run_id="RUN_E01P", case_id="E01_pure", verdict=Verdict.DECLARED_BUT_BROKEN, offset_s=3
        ),
        # Both E04 sub-cases pass -> E04 collapses to works
        _rec(run_id="RUN_E04D", case_id="E04_decline", verdict=Verdict.WORKS, offset_s=4),
        _rec(run_id="RUN_E04C", case_id="E04_cancel", verdict=Verdict.WORKS, offset_s=5),
        # Row 2: same client, different protocol version -> distinct row!
        _rec(
            run_id="RUN_LEGACY",
            case_id="E01_code",
            verdict=Verdict.NOT_DECLARED,
            protocol_version="2025-11-25",
            offset_s=6,
        ),
    ]

    rows = build_matrix_rows(records)
    assert len(rows) == 2

    row_26 = next(r for r in rows if r.protocol_version == "2026-07-28")
    assert row_26.cells["E01"].verdict is Verdict.PARTIAL
    assert set(row_26.cells["E01"].run_ids) == {"RUN_E01C_NEW", "RUN_E01P"}
    assert "RUN_E01C_OLD" not in row_26.cells["E01"].run_ids
    assert row_26.cells["E04"].verdict is Verdict.WORKS
    assert row_26.cells["E02"].verdict is Verdict.UNTESTED

    md = render_compatibility_markdown(records)
    assert "Generated automatically" in md
    assert "do not edit" in md.lower()
    assert "RUN_E01C_NEW" in md
    assert "RUN_E01P" in md
    assert "RUN_E01C_OLD" not in md
    assert "results/runs/claude-code.jsonl" in md
    assert "2025-11-25" in md
    assert "2026-07-28" in md
