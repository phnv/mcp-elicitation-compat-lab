"""Guided manual testing flow for `lab next` (T039, ADR-0006, ADR-0011)."""

from __future__ import annotations

import argparse
import platform
import sys
import threading
import time
from collections.abc import Callable, Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import uvicorn

from lab.cases import ALL_CASES, CaseSpec, implemented_cases
from lab.cli.progress import next_pending_case
from lab.cli.waiter import WaitResult, wait_for_observation
from lab.matrix import DEFAULT_MATRIX_PATH, write_compatibility_markdown
from lab.records import (
    DEFAULT_RUNS_DIR,
    DEFAULT_STAGING_PATH,
    RunRecord,
    RunSource,
    StagedObservation,
    Transport,
    Verdict,
    append_run_record,
    new_ulid,
    read_run_records,
    read_staged_observations,
)
from lab.server.http import create_http_app
from lab.verdict import derive_verdict

_VALID_VERDICTS = {v.value: v for v in Verdict}


def build_run_record_from_observation(
    case: CaseSpec,
    obs: StagedObservation,
    *,
    client: str,
    surface: str,
    os_name: str,
    model: str | None,
    ui_rendered: bool | None,
    human_answered: bool | None,
    fallback_skipped_person: bool | None,
    notes: str,
    client_settings: dict[str, Any] | None = None,
    override_verdict: Verdict | None = None,
    override_reason: str | None = None,
) -> RunRecord:
    """Merge a staged server observation with owner answers into one immutable `RunRecord`."""
    derived = derive_verdict(
        case,
        obs,
        source=RunSource.RUN,
        ui_rendered=ui_rendered,
        human_answered=human_answered,
        fallback_skipped_person=fallback_skipped_person,
    )
    effective = override_verdict if override_verdict is not None else derived
    final_notes = notes
    if effective is Verdict.NOT_TESTABLE and not final_notes.strip() and override_reason:
        final_notes = override_reason

    return RunRecord(
        run_id=obs.run_id,
        date=obs.timestamp,
        case_id=case.case_id,
        client=client,
        client_version=obs.client_version,
        surface=surface,
        os=os_name,
        model=model,
        transport=obs.transport,
        protocol_version=obs.protocol_version,
        declared_capabilities=obs.declared_capabilities,
        model_capability_seen=obs.model_capability_seen,
        request_sent=obs.request_sent,
        ui_rendered=ui_rendered,
        action=obs.action,
        content_valid=obs.content_valid,
        code_matched=obs.code_matched,
        human_answered=human_answered,
        fallback_skipped_person=fallback_skipped_person,
        client_settings=client_settings or {},
        rounds=obs.rounds,
        elapsed_ms=obs.elapsed_ms,
        error=obs.error,
        source=RunSource.RUN,
        derived_verdict=derived,
        override_verdict=override_verdict,
        override_reason=override_reason,
        verdict=effective,
        notes=final_notes,
    )


def build_x_or_h_record(
    case: CaseSpec,
    *,
    source: RunSource,
    client: str,
    surface: str,
    os_name: str,
    model: str | None,
    transport: Transport | None,
    protocol_version: str | None,
    notes: str,
    override_verdict: Verdict | None = None,
    override_reason: str | None = None,
) -> RunRecord:
    """Create a `RunRecord` for `x` (`nothing_reached`) or `h` (`hang`) with null server fields."""
    if source not in (RunSource.NOTHING_REACHED, RunSource.HANG):
        raise ValueError(f"Expected nothing_reached or hang, got {source}")
    derived = derive_verdict(case, None, source=source)
    effective = override_verdict if override_verdict is not None else derived
    return RunRecord(
        run_id=new_ulid(),
        date=datetime.now(UTC),
        case_id=case.case_id,
        client=client,
        client_version=None,
        surface=surface,
        os=os_name,
        model=model,
        transport=transport,
        protocol_version=protocol_version,
        declared_capabilities=None,
        model_capability_seen=None,
        request_sent=None,
        ui_rendered=False if source is RunSource.NOTHING_REACHED else None,
        action=None,
        content_valid=None,
        code_matched=None,
        human_answered=False if source is RunSource.NOTHING_REACHED else None,
        fallback_skipped_person=None,
        client_settings={},
        rounds=None,
        elapsed_ms=None,
        error=None,
        source=source,
        derived_verdict=derived,
        override_verdict=override_verdict,
        override_reason=override_reason,
        verdict=effective,
        notes=notes,
    )


def _ask_yes_no(prompt: str, input_fn: Callable[[str], str]) -> bool:
    while True:
        raw = input_fn(f"{prompt} [y/n]: ").strip().lower()
        if raw in ("y", "yes"):
            return True
        if raw in ("n", "no"):
            return False


def _ask_non_empty(prompt: str, input_fn: Callable[[str], str]) -> str:
    while True:
        raw = input_fn(f"{prompt}: ").strip()
        if raw:
            return raw


def _ask_override(
    derived: Verdict,
    input_fn: Callable[[str], str],
    print_fn: Callable[[str], None],
) -> tuple[Verdict | None, str | None]:
    print_fn(f"Derived verdict: {derived.value}")
    choices = ", ".join(v.value for v in Verdict if v is not Verdict.UNTESTED)
    while True:
        raw = input_fn(f"Override verdict? (Enter to keep, or one of: {choices}): ").strip().lower()
        if not raw:
            return (None, None)
        if raw in _VALID_VERDICTS and _VALID_VERDICTS[raw] is not Verdict.UNTESTED:
            reason = _ask_non_empty("Override reason (required)", input_fn)
            return (_VALID_VERDICTS[raw], reason)
        print_fn(f"Invalid verdict: {raw!r}")


class _BackgroundHTTPServer:
    """Runs the local Streamable HTTP probe server in a daemon thread during `lab next`."""

    def __init__(self, *, host: str, port: int, staging_path: Path) -> None:
        self._app, _ = create_http_app(staging_path=staging_path, host=host)
        config = uvicorn.Config(self._app, host=host, port=port, log_level="warning")
        self._server = uvicorn.Server(config)
        self._thread = threading.Thread(target=self._server.run, daemon=True)

    def start(self) -> None:
        self._thread.start()
        deadline = time.monotonic() + 5.0
        while not self._server.started and time.monotonic() < deadline:
            if not self._thread.is_alive():
                raise OSError("Local HTTP probe server failed to start")
            time.sleep(0.05)

    def stop(self) -> None:
        self._server.should_exit = True
        self._thread.join(timeout=3.0)


def run_session(
    *,
    client: str,
    surface: str,
    transport: Transport | None,
    protocol_version: str | None,
    os_name: str,
    model: str | None,
    cases: Sequence[CaseSpec],
    runs_dir: Path = DEFAULT_RUNS_DIR,
    staging_path: Path = DEFAULT_STAGING_PATH,
    matrix_path: Path = DEFAULT_MATRIX_PATH,
    redo: str | None = None,
    port: int = 8765,
    start_http: bool = True,
    input_fn: Callable[[str], str] = input,
    print_fn: Callable[[str], None] = print,
    wait_fn: Callable[..., WaitResult] = wait_for_observation,
) -> int:
    """Execute one guided manual testing session until completion or `q`."""
    http_server: _BackgroundHTTPServer | None = None
    seen_run_ids = {o.run_id for o in read_staged_observations(staging_path)}
    pending_redo = redo

    try:
        while True:
            existing = read_run_records(runs_dir)
            case, done, total = next_pending_case(
                existing,
                cases,
                client=client,
                surface=surface,
                transport=transport,
                protocol_version=protocol_version,
                redo=pending_redo,
            )
            pending_redo = None

            if case is None:
                print_fn(f"\nAll {total}/{total} cases recorded for {client} ({surface}). Done!")
                return 0

            needs_http = (transport is Transport.HTTP) or case.needs_http
            if needs_http and start_http and http_server is None:
                http_server = _BackgroundHTTPServer(
                    host="127.0.0.1", port=port, staging_path=staging_path
                )
                http_server.start()
                print_fn(f"[server] Streamable HTTP running at http://127.0.0.1:{port}/mcp")

            print_fn("")
            print_fn(f"=== [{done}/{total}] {client} ({surface}) — Case {case.case_id} ===")
            print_fn("Paste this exact prompt into the client:")
            print_fn(f"  {case.prompt_template}")
            print_fn(
                "Waiting for server observation... "
                "[x] nothing reached server   [h] client hang   [q] quit"
            )

            prompt_shown_at = datetime.now(UTC)
            while True:
                outcome = wait_fn(
                    staging_path=staging_path,
                    client=client,
                    case_id=case.case_id,
                    since=prompt_shown_at,
                    seen_run_ids=seen_run_ids,
                )
                if outcome.kind == "ambiguous":
                    cand = outcome.observation
                    assert cand is not None
                    seen_run_ids.add(cand.run_id)
                    confirm_match = _ask_yes_no(
                        f"Observed {cand.case_id} from client_name={cand.client_name!r} "
                        f"(expected {client!r}). Match this session?",
                        input_fn,
                    )
                    if confirm_match:
                        outcome = WaitResult(kind="observation", observation=cand)
                        break
                    continue
                break

            if outcome.kind == "quit":
                print_fn("Session paused. Run `lab next` again to resume where you left off.")
                return 0

            if outcome.kind in ("nothing_reached", "hang"):
                source = (
                    RunSource.NOTHING_REACHED
                    if outcome.kind == "nothing_reached"
                    else RunSource.HANG
                )
                reason = _ask_non_empty(f"Reason for {source.value}", input_fn)
                derived = derive_verdict(case, None, source=source)
                override_v, override_r = _ask_override(derived, input_fn, print_fn)
                record = build_x_or_h_record(
                    case,
                    source=source,
                    client=client,
                    surface=surface,
                    os_name=os_name,
                    model=model,
                    transport=transport,
                    protocol_version=protocol_version,
                    notes=reason,
                    override_verdict=override_v,
                    override_reason=override_r,
                )
            else:
                obs = outcome.observation
                assert obs is not None
                seen_run_ids.add(obs.run_id)
                print_fn(
                    f"\n[observed] run_id={obs.run_id} protocol={obs.protocol_version} "
                    f"action={obs.action.value} content_valid={obs.content_valid} "
                    f"code_matched={obs.code_matched} elapsed_ms={obs.elapsed_ms}"
                )
                if obs.error:
                    print_fn(f"  error: {obs.error}")

                ui_prompt = (
                    "Did you see a form?"
                    if case.kind == "elicitation"
                    else "Did you see the question or link?"
                )
                ui_rendered: bool | None = None
                human_answered: bool | None = None
                skipped: bool | None = None

                if case.kind == "model_request":
                    human_answered = False
                else:
                    ui_rendered = _ask_yes_no(ui_prompt, input_fn)
                    human_answered = _ask_yes_no("Did you answer it yourself?", input_fn)
                    if case.kind == "fallback":
                        skipped = _ask_yes_no("Did the client or model skip you?", input_fn)

                notes = input_fn("Optional note (Enter to skip): ").strip()
                derived = derive_verdict(
                    case,
                    obs,
                    source=RunSource.RUN,
                    ui_rendered=ui_rendered,
                    human_answered=human_answered,
                    fallback_skipped_person=skipped,
                )
                override_v, override_r = _ask_override(derived, input_fn, print_fn)
                if (override_v or derived) is Verdict.NOT_TESTABLE and not notes:
                    notes = override_r or _ask_non_empty(
                        "Notes required for not_testable", input_fn
                    )
                record = build_run_record_from_observation(
                    case,
                    obs,
                    client=client,
                    surface=surface,
                    os_name=os_name,
                    model=model,
                    ui_rendered=ui_rendered,
                    human_answered=human_answered,
                    fallback_skipped_person=skipped,
                    notes=notes,
                    override_verdict=override_v,
                    override_reason=override_r,
                )

            out_file = append_run_record(record, runs_dir=runs_dir)
            write_compatibility_markdown(runs_dir=runs_dir, output_path=matrix_path)
            print_fn(f"Saved {record.verdict.value} ({record.run_id}) -> {out_file}")
            print_fn(f"Regenerated {matrix_path}")

            cont = input_fn("Press Enter for next case, or 'q' to quit: ").strip().lower()
            if cont == "q":
                print_fn("Session paused. Run `lab next` again to resume.")
                return 0
    finally:
        if http_server is not None:
            http_server.stop()


def run_next(args: argparse.Namespace) -> int:
    """CLI handler for `lab next`."""
    client: str = args.client
    surface: str = args.surface or ("web" if client.lower() == "inspector" else "default")
    transport = (
        Transport(args.transport)
        if args.transport
        else (Transport.HTTP if client.lower() == "inspector" else None)
    )
    os_name: str = args.os_name or platform.system().lower()
    cases = list(ALL_CASES) if args.all_cases else implemented_cases()

    try:
        return run_session(
            client=client,
            surface=surface,
            transport=transport,
            protocol_version=args.protocol,
            os_name=os_name,
            model=args.model,
            cases=cases,
            redo=args.redo,
            port=args.port,
        )
    except KeyError as exc:
        print(f"Invalid arguments: {exc}", file=sys.stderr)
        return 2
    except OSError as exc:
        print(f"Server could not start: {exc}", file=sys.stderr)
        return 3
