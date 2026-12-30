"""Tests for `lab check` schema validation and redaction leak scanning (T045, FR-025, ADR-0013)."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path

from lab.cli import main
from lab.matrix import write_compatibility_markdown
from lab.records import RunRecord, RunSource, Transport, Verdict, append_run_record


def test_check_fails_on_schema_violation(tmp_path: Path) -> None:
    runs_dir = tmp_path / "runs"
    runs_dir.mkdir()
    matrix_path = tmp_path / "COMPATIBILITY.md"
    matrix_path.write_text("", encoding="utf-8")

    # Write a line missing required fields and containing an unknown extra property
    bad_file = runs_dir / "broken.jsonl"
    bad_file.write_text(
        json.dumps({"schema_version": 1, "extra_bad": True}) + "\n", encoding="utf-8"
    )

    assert main(["check", "--runs-dir", str(runs_dir), "--matrix", str(matrix_path)]) != 0


def test_check_fails_on_unredacted_token_or_home_path(tmp_path: Path) -> None:
    runs_dir = tmp_path / "runs"
    matrix_path = tmp_path / "COMPATIBILITY.md"

    rec = RunRecord(
        run_id="01LEAK00000000000000000001",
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
        notes="clean note",
    )
    path = append_run_record(rec, runs_dir=runs_dir)
    write_compatibility_markdown(runs_dir=runs_dir, output_path=matrix_path)
    assert main(["check", "--runs-dir", str(runs_dir), "--matrix", str(matrix_path)]) == 0

    # Inject a raw home path bypassing append_run_record redaction
    raw_line = path.read_text(encoding="utf-8").replace(
        "clean note", "failed in /home/alice/secret"
    )
    path.write_text(raw_line, encoding="utf-8")
    write_compatibility_markdown(runs_dir=runs_dir, output_path=matrix_path)
    assert main(["check", "--runs-dir", str(runs_dir), "--matrix", str(matrix_path)]) != 0

    # Inject an unredacted bearer token
    raw_line2 = raw_line.replace("/home/alice/secret", "Bearer realSecretToken123456")
    path.write_text(raw_line2, encoding="utf-8")
    write_compatibility_markdown(runs_dir=runs_dir, output_path=matrix_path)
    assert main(["check", "--runs-dir", str(runs_dir), "--matrix", str(matrix_path)]) != 0

    # Inject a JSON-escaped Windows home path (C:\\Users\\Bob\\notes) -> must be caught (T103)
    win_payload = json.loads(raw_line)
    win_payload["notes"] = r"failed at C:\Users\Bob\notes"
    path.write_text(json.dumps(win_payload) + "\n", encoding="utf-8")
    write_compatibility_markdown(runs_dir=runs_dir, output_path=matrix_path)
    assert main(["check", "--runs-dir", str(runs_dir), "--matrix", str(matrix_path)]) != 0

    # Inject a JSON-escaped WSL UNC home path -> must be caught (T103)
    wsl_payload = json.loads(raw_line)
    wsl_payload["notes"] = r"failed at \\wsl.localhost\Ubuntu\home\alice\proj"
    path.write_text(json.dumps(wsl_payload) + "\n", encoding="utf-8")
    write_compatibility_markdown(runs_dir=runs_dir, output_path=matrix_path)
    assert main(["check", "--runs-dir", str(runs_dir), "--matrix", str(matrix_path)]) != 0
