"""Tests for byte-identical matrix regeneration and `lab check` drift detection (T044, SC-004)."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

from lab.cli import main
from lab.matrix import write_compatibility_markdown
from lab.records import RunRecord, RunSource, Transport, Verdict, append_run_record


def test_byte_identical_regeneration_and_drift_detection(tmp_path: Path) -> None:
    runs_dir = tmp_path / "runs"
    matrix_path = tmp_path / "COMPATIBILITY.md"

    rec = RunRecord(
        run_id="01DRIFT0000000000000000001",
        date=datetime(2026, 12, 30, 12, 0, 0, tzinfo=UTC),
        case_id="E01_code",
        client="inspector",
        surface="web",
        os="linux",
        transport=Transport.HTTP,
        protocol_version="2026-07-28",
        source=RunSource.RUN,
        derived_verdict=Verdict.WORKS,
        verdict=Verdict.WORKS,
        notes="",
    )
    append_run_record(rec, runs_dir=runs_dir)

    first = write_compatibility_markdown(runs_dir=runs_dir, output_path=matrix_path)
    second = write_compatibility_markdown(runs_dir=runs_dir, output_path=matrix_path)
    assert first == second

    # `lab check` passes with matching matrix
    assert main(["check", "--runs-dir", str(runs_dir), "--matrix", str(matrix_path)]) == 0

    # Hand-edit introduces drift -> `lab check` must fail
    matrix_path.write_text(first + "\nmanual edit\n", encoding="utf-8")
    assert main(["check", "--runs-dir", str(runs_dir), "--matrix", str(matrix_path)]) != 0
