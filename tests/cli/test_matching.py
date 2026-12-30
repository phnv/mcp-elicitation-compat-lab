"""Tests for matching staged observations by client, sub-case, and timestamp (T034, FR-016)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from pathlib import Path

from lab.cases import get_case
from lab.cli.next import run_session
from lab.cli.waiter import (
    WaitResult,
    find_ambiguous_observation,
    find_matching_observation,
    wait_for_observation,
)
from lab.records import (
    Action,
    StagedObservation,
    Transport,
    append_staged_observation,
    read_run_records,
)


def _obs(
    *,
    client_name: str,
    case_id: str,
    ts: datetime,
    run_id: str,
) -> StagedObservation:
    return StagedObservation(
        run_id=run_id,
        timestamp=ts,
        case_id=case_id,
        client_name=client_name,
        protocol_version="2026-07-28",
        transport=Transport.HTTP,
        declared_capabilities={"elicitation": {}},
        request_sent=True,
        action=Action.ACCEPT,
        content_valid=True,
        code_matched=True,
        elapsed_ms=50,
        rounds=1,
    )


def test_matching_ignores_older_runs_other_clients_and_other_cases() -> None:
    prompt_time = datetime(2026, 12, 30, 12, 10, 0, tzinfo=UTC)
    observations = [
        # Older than prompt_time -> ignored
        _obs(
            client_name="mcp-inspector",
            case_id="E01_code",
            ts=prompt_time - timedelta(seconds=5),
            run_id="RUN_OLD",
        ),
        # Different client -> ignored
        _obs(
            client_name="claude-code",
            case_id="E01_code",
            ts=prompt_time + timedelta(seconds=1),
            run_id="RUN_OTHER_CLIENT",
        ),
        # Different sub-case -> ignored
        _obs(
            client_name="mcp-inspector",
            case_id="E01_pure",
            ts=prompt_time + timedelta(seconds=2),
            run_id="RUN_OTHER_CASE",
        ),
        # Exact match after prompt_time -> selected
        _obs(
            client_name="mcp-inspector",
            case_id="E01_code",
            ts=prompt_time + timedelta(seconds=3),
            run_id="RUN_MATCH",
        ),
    ]

    matched = find_matching_observation(
        observations,
        client="inspector",
        case_id="E01_code",
        since=prompt_time,
    )
    assert matched is not None
    assert matched.run_id == "RUN_MATCH"

    # Already-seen run_id is ignored
    again = find_matching_observation(
        observations,
        client="inspector",
        case_id="E01_code",
        since=prompt_time,
        seen_run_ids={"RUN_MATCH"},
    )
    assert again is None


def test_ambiguous_client_name_and_unknown_prompt_owner_confirmation(tmp_path: Path) -> None:
    prompt_time = datetime(2026, 12, 30, 12, 10, 0, tzinfo=UTC)
    unknown_obs = _obs(
        client_name="unknown",
        case_id="E01_code",
        ts=prompt_time + timedelta(seconds=1),
        run_id="RUN_UNKNOWN",
    )
    vsc_obs = _obs(
        client_name="Visual Studio Code",
        case_id="E01_code",
        ts=prompt_time + timedelta(seconds=2),
        run_id="RUN_VSC",
    )

    assert (
        find_matching_observation(
            [unknown_obs], client="inspector", case_id="E01_code", since=prompt_time
        )
        is None
    )
    amb = find_ambiguous_observation(
        [unknown_obs], client="inspector", case_id="E01_code", since=prompt_time
    )
    assert amb is not None and amb.run_id == "RUN_UNKNOWN"

    # wait_for_observation returns kind="ambiguous" when staging has unrecognized client_name
    staging = tmp_path / "observations.jsonl"
    append_staged_observation(vsc_obs, path=staging)
    wres = wait_for_observation(
        staging,
        client="vscode",
        case_id="E01_code",
        since=prompt_time,
        key_reader=lambda: "q",
    )
    assert wres.kind == "ambiguous"
    assert wres.observation is not None and wres.observation.run_id == "RUN_VSC"

    # run_session: reject first ambiguous ('n'), accept second ('y'), then complete assessment
    runs_dir = tmp_path / "runs"
    matrix_path = tmp_path / "COMPATIBILITY.md"
    wait_results = iter(
        [
            WaitResult(kind="ambiguous", observation=unknown_obs),
            WaitResult(kind="ambiguous", observation=vsc_obs),
        ]
    )
    answers = iter(
        [
            "n",  # reject unknown_obs
            "y",  # accept vsc_obs
            "y",  # ui_rendered
            "y",  # human_answered
            "",  # notes
            "",  # keep derived verdict
            "q",  # quit
        ]
    )
    outputs: list[str] = []
    code = run_session(
        client="vscode",
        surface="ide",
        transport=Transport.STDIO,
        protocol_version="2026-07-28",
        os_name="linux",
        model=None,
        cases=[get_case("E01_code")],
        runs_dir=runs_dir,
        staging_path=staging,
        matrix_path=matrix_path,
        start_http=False,
        input_fn=lambda _p: next(answers),
        print_fn=outputs.append,
        wait_fn=lambda **_kw: next(wait_results),
    )
    assert code == 0
    recs = read_run_records(runs_dir)
    assert len(recs) == 1
    assert recs[0].run_id == "RUN_VSC"
