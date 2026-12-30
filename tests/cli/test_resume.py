"""Tests for progress and resume computed from records with no state file (T033, FR-014, SC-002)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from pathlib import Path

from lab.cases import implemented_cases
from lab.cli.progress import completed_cases_for_session, next_pending_case
from lab.records import (
    RunRecord,
    RunSource,
    Transport,
    Verdict,
    append_run_record,
    read_run_records,
)


def _rec(
    case_id: str, *, client: str = "inspector", surface: str = "web", offset_s: int = 0
) -> RunRecord:
    return RunRecord(
        date=datetime(2026, 12, 30, 12, 0, 0, tzinfo=UTC) + timedelta(seconds=offset_s),
        case_id=case_id,
        client=client,
        surface=surface,
        os="linux",
        transport=Transport.HTTP,
        protocol_version="2026-07-28",
        source=RunSource.RUN,
        derived_verdict=Verdict.WORKS,
        verdict=Verdict.WORKS,
        notes="",
    )


def test_resume_picks_first_unassessed_subcase_without_state_file(tmp_path: Path) -> None:
    runs_dir = tmp_path / "runs"
    cases = implemented_cases()
    assert [c.case_id for c in cases] == [
        "E01_code",
        "E01_pure",
        "E04_decline",
        "E04_cancel",
        "F1",
    ]

    # Empty runs -> starts at E01_code (0/5)
    nxt, done, total = next_pending_case([], cases, client="inspector", surface="web")
    assert nxt is not None and nxt.case_id == "E01_code"
    assert (done, total) == (0, 5)

    # Record first two cases, simulate quit + restart by reading from disk
    append_run_record(_rec("E01_code", offset_s=1), runs_dir=runs_dir)
    append_run_record(_rec("E01_pure", offset_s=2), runs_dir=runs_dir)
    # Record a duplicate re-run of E01_code and a different client's run
    append_run_record(_rec("E01_code", offset_s=3), runs_dir=runs_dir)
    append_run_record(_rec("E04_decline", client="claude-code", offset_s=4), runs_dir=runs_dir)

    loaded = read_run_records(runs_dir)
    done_map = completed_cases_for_session(loaded, client="inspector", surface="web")
    assert set(done_map.keys()) == {"E01_code", "E01_pure"}
    # Latest run wins for E01_code
    assert done_map["E01_code"].date == datetime(2026, 12, 30, 12, 0, 3, tzinfo=UTC)

    nxt, done, total = next_pending_case(loaded, cases, client="inspector", surface="web")
    assert nxt is not None and nxt.case_id == "E04_decline"
    assert (done, total) == (2, 5)

    # --redo forces re-running an already completed case
    redo_case, done2, total2 = next_pending_case(
        loaded, cases, client="inspector", surface="web", redo="E01_code"
    )
    assert redo_case is not None and redo_case.case_id == "E01_code"
    assert (done2, total2) == (2, 5)
