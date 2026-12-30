"""Observation matcher and single-key waiting loop for `lab next` (T038, ADR-0011)."""

from __future__ import annotations

import select
import sys
import termios
import time
import tty
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Literal

from lab.records import StagedObservation, read_staged_observations, slugify_client


@dataclass(frozen=True)
class WaitResult:
    """Outcome of waiting for a server observation."""

    kind: Literal["observation", "ambiguous", "nothing_reached", "hang", "quit"]
    observation: StagedObservation | None = None


def client_names_match(expected_client: str, observed_client: str) -> bool:
    """Return True if an observed clientInfo name matches the session's target client."""
    exp = slugify_client(expected_client)
    obs = slugify_client(observed_client)
    if exp == obs:
        return True
    if obs == "unknown":
        return False
    exp_tokens = exp.split("-")
    obs_tokens = obs.split("-")
    # Allow e.g. expected="inspector" matching observed="mcp-inspector"
    if len(exp_tokens) <= len(obs_tokens):
        for i in range(len(obs_tokens) - len(exp_tokens) + 1):
            if obs_tokens[i : i + len(exp_tokens)] == exp_tokens:
                return True
    return False


def find_matching_observation(
    observations: Sequence[StagedObservation],
    *,
    client: str,
    case_id: str,
    since: datetime,
    seen_run_ids: set[str] | None = None,
) -> StagedObservation | None:
    """Find the first unseen observation matching client, sub-case, and timestamp >= since."""
    seen = seen_run_ids or set()
    for obs in observations:
        if obs.run_id in seen:
            continue
        if obs.case_id != case_id:
            continue
        if obs.timestamp < since:
            continue
        if not client_names_match(client, obs.client_name):
            continue
        return obs
    return None


def find_ambiguous_observation(
    observations: Sequence[StagedObservation],
    *,
    client: str,
    case_id: str,
    since: datetime,
    seen_run_ids: set[str] | None = None,
) -> StagedObservation | None:
    """Find an unseen observation for the right case/timestamp whose client_name did not match."""
    seen = seen_run_ids or set()
    for obs in observations:
        if obs.run_id in seen:
            continue
        if obs.case_id != case_id:
            continue
        if obs.timestamp < since:
            continue
        if not client_names_match(client, obs.client_name):
            return obs
    return None


def _read_single_key_nonblocking(timeout: float) -> str | None:
    if not sys.stdin.isatty():
        time.sleep(timeout)
        return None
    ready, _, _ = select.select([sys.stdin], [], [], timeout)
    if ready:
        ch = sys.stdin.read(1)
        return ch.lower() if ch else None
    return None


def wait_for_observation(
    staging_path: Path,
    *,
    client: str,
    case_id: str,
    since: datetime,
    seen_run_ids: set[str] | None = None,
    poll_interval: float = 0.25,
    key_reader: Callable[[], str | None] | None = None,
) -> WaitResult:
    """Poll `.lab-staging/observations.jsonl` while listening for `x`, `h`, or `q`."""
    use_raw_tty = key_reader is None and sys.stdin.isatty()
    fd = sys.stdin.fileno() if use_raw_tty else -1
    old_settings = termios.tcgetattr(fd) if use_raw_tty else None
    try:
        if use_raw_tty:
            tty.setcbreak(fd)
        while True:
            observations = read_staged_observations(staging_path)
            matched = find_matching_observation(
                observations,
                client=client,
                case_id=case_id,
                since=since,
                seen_run_ids=seen_run_ids,
            )
            if matched is not None:
                return WaitResult(kind="observation", observation=matched)

            ambiguous = find_ambiguous_observation(
                observations,
                client=client,
                case_id=case_id,
                since=since,
                seen_run_ids=seen_run_ids,
            )
            if ambiguous is not None:
                return WaitResult(kind="ambiguous", observation=ambiguous)

            key = (
                key_reader()
                if key_reader is not None
                else _read_single_key_nonblocking(poll_interval)
            )
            if key == "x":
                return WaitResult(kind="nothing_reached")
            if key == "h":
                return WaitResult(kind="hang")
            if key == "q":
                return WaitResult(kind="quit")
    finally:
        if use_raw_tty and old_settings is not None:
            termios.tcsetattr(fd, termios.TCSADRAIN, old_settings)
