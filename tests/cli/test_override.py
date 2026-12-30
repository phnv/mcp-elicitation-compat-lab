"""Tests for verdict display, override with reason, and interactive `lab next` session (T036)."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

from lab.cases import get_case
from lab.cli.next import run_session
from lab.cli.waiter import WaitResult
from lab.records import (
    Action,
    RunSource,
    StagedObservation,
    Transport,
    Verdict,
    read_run_records,
)


def test_interactive_session_displays_verdict_and_records_override(tmp_path: Path) -> None:
    runs_dir = tmp_path / "runs"
    staging_path = tmp_path / "observations.jsonl"
    matrix_path = tmp_path / "COMPATIBILITY.md"

    obs = StagedObservation(
        run_id="01TEST00000000000000000001",
        timestamp=datetime.now(UTC),
        case_id="E01_code",
        client_name="inspector",
        client_version="0.14.0",
        protocol_version="2026-07-28",
        transport=Transport.HTTP,
        declared_capabilities={"elicitation": {"form": {}}},
        request_sent=True,
        action=Action.ACCEPT,
        content_valid=True,
        code_matched=True,
        elapsed_ms=250,
        rounds=1,
    )

    # Simulated owner answers:
    # 1. Did you see a form? -> y
    # 2. Did you answer it yourself? -> y
    # 3. Optional note -> "button label clipped"
    # 4. Override verdict? -> declared_but_broken
    # 5. Override reason -> "Confirm button was half off-screen"
    # 6. Next action -> q (quit)
    answers = iter(
        [
            "y",
            "y",
            "button label clipped",
            "declared_but_broken",
            "Confirm button was half off-screen",
            "q",
        ]
    )
    outputs: list[str] = []

    def fake_wait(**_kwargs: object) -> WaitResult:
        return WaitResult(kind="observation", observation=obs)

    code = run_session(
        client="inspector",
        surface="web",
        transport=Transport.HTTP,
        protocol_version="2026-07-28",
        os_name="linux",
        model=None,
        cases=[get_case("E01_code"), get_case("E01_pure")],
        runs_dir=runs_dir,
        staging_path=staging_path,
        matrix_path=matrix_path,
        input_fn=lambda _prompt: next(answers),
        print_fn=outputs.append,
        wait_fn=fake_wait,
        start_http=False,
    )

    assert code == 0
    joined = "\n".join(outputs)
    assert "Derived verdict: works" in joined
    records = read_run_records(runs_dir)
    assert len(records) == 1
    rec = records[0]
    assert rec.run_id == obs.run_id
    assert rec.source is RunSource.RUN
    assert rec.derived_verdict is Verdict.WORKS
    assert rec.override_verdict is Verdict.DECLARED_BUT_BROKEN
    assert rec.override_reason == "Confirm button was half off-screen"
    assert rec.verdict is Verdict.DECLARED_BUT_BROKEN
    assert rec.ui_rendered is True
    assert rec.human_answered is True
    assert matrix_path.exists()
