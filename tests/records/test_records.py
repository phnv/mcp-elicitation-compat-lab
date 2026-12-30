"""Tests for evidence models, schema validity, redaction, and append-only store (ADR-0006)."""

from __future__ import annotations

import json
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path

import jsonschema
import pytest
from pydantic import ValidationError

from lab.records import (
    Action,
    RunRecord,
    RunSource,
    StagedObservation,
    Transport,
    Verdict,
    append_run_record,
    append_staged_observation,
    new_ulid,
    read_run_records,
    read_staged_observations,
    redact_text,
    scan_text_for_leaks,
)

SCHEMA_PATH = (
    Path(__file__).resolve().parents[2]
    / "specs"
    / "001-elicitation-compat-lab"
    / "contracts"
    / "run-record.schema.json"
)


def _sample_record(**overrides: object) -> RunRecord:
    base: dict[str, object] = {
        "run_id": new_ulid(),
        "date": datetime.now(UTC),
        "case_id": "E01_code",
        "client": "MCP Inspector",
        "client_version": "0.14.0",
        "surface": "web",
        "os": "linux",
        "model": None,
        "transport": Transport.HTTP,
        "protocol_version": "2026-07-28",
        "declared_capabilities": {"elicitation": {"form": {}}},
        "model_capability_seen": None,
        "request_sent": True,
        "ui_rendered": True,
        "action": Action.ACCEPT,
        "content_valid": True,
        "code_matched": True,
        "human_answered": True,
        "fallback_skipped_person": None,
        "client_settings": {},
        "rounds": 1,
        "elapsed_ms": 420,
        "error": None,
        "source": RunSource.RUN,
        "derived_verdict": Verdict.WORKS,
        "override_verdict": None,
        "override_reason": None,
        "verdict": Verdict.WORKS,
        "notes": "",
    }
    base.update(overrides)
    return RunRecord.model_validate(base)


def test_run_record_matches_json_schema() -> None:
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    rec = _sample_record()
    payload = json.loads(rec.model_dump_json())
    jsonschema.validate(instance=payload, schema=schema)


def test_not_testable_requires_non_empty_notes() -> None:
    with pytest.raises(ValidationError, match="not_testable"):
        _sample_record(
            derived_verdict=Verdict.NOT_TESTABLE,
            verdict=Verdict.NOT_TESTABLE,
            notes="   ",
        )

    with pytest.raises(ValidationError, match="not_testable"):
        _sample_record(
            derived_verdict=Verdict.WORKS,
            override_verdict=Verdict.NOT_TESTABLE,
            override_reason="no HTTPS tunnel",
            verdict=Verdict.NOT_TESTABLE,
            notes="",
        )

    valid = _sample_record(
        derived_verdict=Verdict.NOT_TESTABLE,
        verdict=Verdict.NOT_TESTABLE,
        notes="No phone-reachable URL available",
    )
    assert valid.verdict is Verdict.NOT_TESTABLE


def test_override_and_effective_verdict_invariants() -> None:
    with pytest.raises(ValidationError, match="verdict"):
        _sample_record(
            derived_verdict=Verdict.WORKS,
            override_verdict=Verdict.DECLARED_BUT_BROKEN,
            override_reason="UI hid submit button",
            verdict=Verdict.WORKS,
        )

    with pytest.raises(ValidationError, match="override_reason"):
        _sample_record(
            derived_verdict=Verdict.WORKS,
            override_verdict=Verdict.DECLARED_BUT_BROKEN,
            override_reason="",
            verdict=Verdict.DECLARED_BUT_BROKEN,
        )

    rec = _sample_record(
        derived_verdict=Verdict.WORKS,
        override_verdict=Verdict.DECLARED_BUT_BROKEN,
        override_reason="UI cut off half the label",
        verdict=Verdict.DECLARED_BUT_BROKEN,
    )
    assert rec.verdict is Verdict.DECLARED_BUT_BROKEN


def test_nothing_reached_and_hang_require_null_server_fields_and_notes() -> None:
    with pytest.raises(ValidationError, match="server-derived"):
        _sample_record(
            source=RunSource.NOTHING_REACHED,
            derived_verdict=Verdict.DECLARED_BUT_BROKEN,
            verdict=Verdict.DECLARED_BUT_BROKEN,
            notes="Tool never called",
            request_sent=True,
        )

    rec = _sample_record(
        source=RunSource.HANG,
        transport=Transport.HTTP,
        protocol_version=None,
        declared_capabilities=None,
        model_capability_seen=None,
        request_sent=None,
        action=None,
        content_valid=None,
        code_matched=None,
        rounds=None,
        elapsed_ms=None,
        derived_verdict=Verdict.DECLARED_BUT_BROKEN,
        verdict=Verdict.DECLARED_BUT_BROKEN,
        notes="Client spinner froze for 60s",
    )
    assert rec.source is RunSource.HANG


def test_redaction_strips_tokens_and_home_paths(tmp_path: Path) -> None:
    raw = (
        "Failed at /home/alice/projects/lab and C:\\Users\\Bob\\code "
        "with Authorization: Bearer supersecrettoken12345 and lab_tok_abcdef123456"
    )
    cleaned = redact_text(raw, extra_secrets=["my-ephemeral-secret"])
    assert "/home/alice" not in cleaned
    assert "C:\\Users\\Bob" not in cleaned
    assert "supersecrettoken12345" not in cleaned
    assert "lab_tok_abcdef123456" not in cleaned
    assert scan_text_for_leaks(cleaned) == []

    runs_dir = tmp_path / "runs"
    rec = _sample_record(notes=raw)
    path = append_run_record(rec, runs_dir=runs_dir)
    stored_text = path.read_text(encoding="utf-8")
    assert scan_text_for_leaks(stored_text) == []
    loaded = read_run_records(runs_dir)
    assert len(loaded) == 1
    assert "<HOME>" in loaded[0].notes
    assert "<REDACTED>" in loaded[0].notes


def test_concurrent_appends_preserve_every_line(tmp_path: Path) -> None:
    staging = tmp_path / "observations.jsonl"
    runs_dir = tmp_path / "runs"

    def write_obs(i: int) -> None:
        obs = StagedObservation(
            case_id="E01_code",
            client_name="inspector",
            protocol_version="2026-07-28",
            transport=Transport.HTTP,
            declared_capabilities={"elicitation": {}},
            request_sent=True,
            action=Action.ACCEPT,
            content_valid=True,
            code_matched=True,
            elapsed_ms=i,
            rounds=1,
        )
        append_staged_observation(obs, path=staging)

    def write_rec(i: int) -> None:
        append_run_record(_sample_record(elapsed_ms=i, notes=f"run {i}"), runs_dir=runs_dir)

    with ThreadPoolExecutor(max_workers=8) as pool:
        list(pool.map(write_obs, range(30)))
        list(pool.map(write_rec, range(30)))

    obs_list = read_staged_observations(staging)
    rec_list = read_run_records(runs_dir)
    assert len(obs_list) == 30
    assert len({o.run_id for o in obs_list}) == 30
    assert len(rec_list) == 30
    assert len({r.run_id for r in rec_list}) == 30
