"""Evidence models, redaction, and append-only JSONL stores (ADR-0006, ADR-0011, ADR-0013)."""

from __future__ import annotations

import fcntl
import json
import os
import re
import secrets
import time
from collections.abc import Sequence
from datetime import UTC, datetime
from enum import StrEnum
from pathlib import Path
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, model_validator

SCHEMA_VERSION = 1
DEFAULT_STAGING_PATH = Path(".lab-staging/observations.jsonl")
DEFAULT_RUNS_DIR = Path("results/runs")

_CROCKFORD = "0123456789ABCDEFGHJKMNPQRSTVWXYZ"


def new_ulid() -> str:
    """Generate a 26-character Crockford Base32 ULID."""
    ts_ms = int(time.time() * 1000)
    rand_bits = secrets.randbits(80)
    value = (ts_ms << 80) | rand_bits
    chars: list[str] = []
    for _ in range(26):
        chars.append(_CROCKFORD[value & 0x1F])
        value >>= 5
    return "".join(reversed(chars))


def slugify_client(client: str) -> str:
    """Convert a client name to a safe filename slug."""
    slug = re.sub(r"[^a-z0-9]+", "-", client.strip().lower()).strip("-")
    return slug or "unknown"


class Verdict(StrEnum):
    WORKS = "works"
    PARTIAL = "partial"
    DECLARED_BUT_BROKEN = "declared_but_broken"
    NOT_DECLARED = "not_declared"
    NOT_TESTABLE = "not_testable"
    UNTESTED = "untested"


class Action(StrEnum):
    ACCEPT = "accept"
    DECLINE = "decline"
    CANCEL = "cancel"
    NONE = "none"
    ERROR = "error"


class Transport(StrEnum):
    STDIO = "stdio"
    HTTP = "http"


class RunSource(StrEnum):
    RUN = "run"
    NOTHING_REACHED = "nothing_reached"
    HANG = "hang"


# Redaction patterns (ADR-0006, ADR-0013)
_REDACTION_PATTERNS: tuple[tuple[re.Pattern[str], str], ...] = (
    # Bearer / Authorization tokens
    (re.compile(r"(?i)\b(Bearer\s+)[A-Za-z0-9._~+/=-]{8,}"), r"\1<REDACTED>"),
    # Lab-minted tokens or common API token prefixes
    (
        re.compile(r"\b(?:lab_tok|sk|ghp|gho|github_pat|xoxb|xoxp)_[A-Za-z0-9_-]{8,}\b"),
        "<REDACTED>",
    ),
    # Query/assignment token values
    (
        re.compile(r"(?i)\b(token|api_key|secret|password)\s*[=:]\s*[A-Za-z0-9._~+/=-]{12,}"),
        r"\1=<REDACTED>",
    ),
    # WSL UNC home paths
    (re.compile(r"\\\\wsl(?:\.localhost|\$)\\[^\\/\s]+\\home\\[^\\/\s]+", re.IGNORECASE), "<HOME>"),
    # Unix / Linux / macOS home paths
    (re.compile(r"/(?:home|Users)/[A-Za-z0-9._-]+"), "<HOME>"),
    # Windows home paths (forward or backslash)
    (re.compile(r"[A-Za-z]:[/\\]Users[/\\][^/\\\s\"']+"), "<HOME>"),
)

_SCAN_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("bearer_token", re.compile(r"(?i)\bBearer\s+(?!<REDACTED>)[A-Za-z0-9._~+/=-]{8,}")),
    (
        "secret_token",
        re.compile(r"\b(?:lab_tok|sk|ghp|gho|github_pat|xoxb|xoxp)_[A-Za-z0-9_-]{8,}\b"),
    ),
    (
        "assigned_secret",
        re.compile(
            r"(?i)\b(?:token|api_key|secret|password)\s*[=:]\s*(?!<REDACTED>)[A-Za-z0-9._~+/=-]{12,}"
        ),
    ),
    (
        "wsl_home_path",
        re.compile(
            r"\\{2,}wsl(?:\.localhost|\$)\\+[^\\/\s\"']+\\+home\\+[^\\/\s\"']+",
            re.IGNORECASE,
        ),
    ),
    ("unix_home_path", re.compile(r"/(?:home|Users)/[A-Za-z0-9._-]+")),
    ("windows_home_path", re.compile(r"[A-Za-z]:(?:/|\\+)Users(?:/|\\+)[^/\\\s\"']+")),
)


def redact_text(text: str, *, extra_secrets: Sequence[str] = ()) -> str:
    """Redact tokens, home paths, and any explicit runtime secrets from a string."""
    out = text
    for secret in extra_secrets:
        if secret and len(secret) >= 4:
            out = out.replace(secret, "<REDACTED>")
    for pattern, replacement in _REDACTION_PATTERNS:
        out = pattern.sub(replacement, out)
    return out


def redact_value(value: Any, *, extra_secrets: Sequence[str] = ()) -> Any:
    """Recursively redact strings inside dicts, lists, and scalars."""
    if isinstance(value, str):
        return redact_text(value, extra_secrets=extra_secrets)
    if isinstance(value, list):
        return [redact_value(v, extra_secrets=extra_secrets) for v in value]
    if isinstance(value, dict):
        return {k: redact_value(v, extra_secrets=extra_secrets) for k, v in value.items()}
    return value


def scan_text_for_leaks(text: str) -> list[str]:
    """Return a list of leak descriptions found in `text` (empty if clean)."""
    findings: list[str] = []
    for label, pattern in _SCAN_PATTERNS:
        if pattern.search(text):
            findings.append(label)
    return findings


def scan_value_for_leaks(value: Any) -> list[str]:
    """Recursively scan decoded JSON values (strings, lists, dicts) for leaks."""
    found: list[str] = []
    if isinstance(value, str):
        found.extend(scan_text_for_leaks(value))
    elif isinstance(value, list):
        for item in value:
            found.extend(scan_value_for_leaks(item))
    elif isinstance(value, dict):
        for k, v in value.items():
            if isinstance(k, str):
                found.extend(scan_text_for_leaks(k))
            found.extend(scan_value_for_leaks(v))
    return sorted(set(found))


class StagedObservation(BaseModel):
    """Ephemeral server-side observation written to `.lab-staging/observations.jsonl`."""

    model_config = ConfigDict(extra="forbid")

    schema_version: int = Field(default=SCHEMA_VERSION, ge=1)
    run_id: str = Field(default_factory=new_ulid, min_length=1)
    timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))
    case_id: str = Field(min_length=1)
    client_name: str = Field(min_length=1)
    client_version: str | None = None
    protocol_version: str = Field(min_length=1)
    transport: Transport
    declared_capabilities: dict[str, Any] = Field(default_factory=dict)
    request_sent: bool
    action: Action
    content_valid: bool | None = None
    code_matched: bool | None = None
    elapsed_ms: int = Field(ge=0)
    error: str | None = None
    rounds: int = Field(ge=0)
    model_capability_seen: dict[str, Any] | None = None


class RunRecord(BaseModel):
    """Committed, immutable run record (one JSON line per run in `results/runs/*.jsonl`)."""

    model_config = ConfigDict(extra="forbid")

    schema_version: int = Field(default=SCHEMA_VERSION, ge=1)
    run_id: str = Field(default_factory=new_ulid, min_length=1)
    date: datetime = Field(default_factory=lambda: datetime.now(UTC))
    case_id: str = Field(min_length=1)
    client: str = Field(min_length=1)
    client_version: str | None = None
    surface: str
    os: str
    model: str | None = None
    transport: Transport | None = None
    protocol_version: str | None = None
    declared_capabilities: dict[str, Any] | None = None
    model_capability_seen: dict[str, Any] | None = None
    request_sent: bool | None = None
    ui_rendered: bool | None = None
    action: Action | None = None
    content_valid: bool | None = None
    code_matched: bool | None = None
    human_answered: bool | None = None
    fallback_skipped_person: bool | None = None
    client_settings: dict[str, Any] = Field(default_factory=dict)
    rounds: int | None = Field(default=None, ge=0)
    elapsed_ms: int | None = Field(default=None, ge=0)
    error: str | None = None
    source: RunSource
    derived_verdict: Verdict
    override_verdict: Verdict | None = None
    override_reason: str | None = None
    verdict: Verdict
    notes: str

    @model_validator(mode="after")
    def _validate_invariants(self) -> RunRecord:
        expected_verdict = (
            self.override_verdict if self.override_verdict is not None else self.derived_verdict
        )
        if self.verdict != expected_verdict:
            raise ValueError(
                f"verdict ({self.verdict}) must equal override_verdict if set else "
                f"derived_verdict ({expected_verdict})"
            )
        if self.override_verdict is not None and not (self.override_reason or "").strip():
            raise ValueError("override_verdict requires a non-empty override_reason")
        if (
            Verdict.NOT_TESTABLE in (self.verdict, self.derived_verdict, self.override_verdict)
            and not self.notes.strip()
        ):
            raise ValueError("not_testable requires non-empty notes (ADR-0006)")
        if self.source in (RunSource.NOTHING_REACHED, RunSource.HANG):
            if not self.notes.strip():
                raise ValueError(f"source={self.source} requires a non-empty reason in notes")
            server_fields = (
                "declared_capabilities",
                "model_capability_seen",
                "request_sent",
                "action",
                "content_valid",
                "code_matched",
                "rounds",
                "elapsed_ms",
            )
            non_null = [f for f in server_fields if getattr(self, f) is not None]
            if non_null:
                raise ValueError(
                    f"source={self.source} must leave server-derived fields null; got {non_null}"
                )
        return self


def _append_jsonl_line(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    line = json.dumps(payload, separators=(",", ":"), ensure_ascii=False) + "\n"
    with path.open("a", encoding="utf-8") as fh:
        fcntl.flock(fh.fileno(), fcntl.LOCK_EX)
        try:
            fh.write(line)
            fh.flush()
            os.fsync(fh.fileno())
        finally:
            fcntl.flock(fh.fileno(), fcntl.LOCK_UN)


def append_staged_observation(
    obs: StagedObservation,
    path: Path = DEFAULT_STAGING_PATH,
    *,
    extra_secrets: Sequence[str] = (),
) -> StagedObservation:
    """Redact and atomically append a staged observation line."""
    raw = json.loads(obs.model_dump_json())
    cleaned = redact_value(raw, extra_secrets=extra_secrets)
    validated = StagedObservation.model_validate(cleaned)
    _append_jsonl_line(path, json.loads(validated.model_dump_json()))
    return validated


def read_staged_observations(path: Path = DEFAULT_STAGING_PATH) -> list[StagedObservation]:
    """Read all valid staged observations from `path` (empty list if missing)."""
    if not path.exists():
        return []
    observations: list[StagedObservation] = []
    with path.open("r", encoding="utf-8") as fh:
        for line in fh:
            stripped = line.strip()
            if not stripped:
                continue
            observations.append(StagedObservation.model_validate_json(stripped))
    return observations


def run_file_for_client(client: str, runs_dir: Path = DEFAULT_RUNS_DIR) -> Path:
    """Return the committed JSONL path for a given client name."""
    return runs_dir / f"{slugify_client(client)}.jsonl"


def append_run_record(
    record: RunRecord,
    runs_dir: Path = DEFAULT_RUNS_DIR,
    *,
    extra_secrets: Sequence[str] = (),
) -> Path:
    """Redact and atomically append one complete `RunRecord` line (never rewrites)."""
    raw = json.loads(record.model_dump_json())
    cleaned = redact_value(raw, extra_secrets=extra_secrets)
    validated = RunRecord.model_validate(cleaned)
    target = run_file_for_client(validated.client, runs_dir=runs_dir)
    _append_jsonl_line(target, json.loads(validated.model_dump_json()))
    return target


def read_run_records(runs_dir: Path = DEFAULT_RUNS_DIR) -> list[RunRecord]:
    """Read all committed `RunRecord` lines across `runs_dir/*.jsonl` in deterministic order."""
    if not runs_dir.exists():
        return []
    records: list[RunRecord] = []
    for path in sorted(runs_dir.glob("*.jsonl")):
        with path.open("r", encoding="utf-8") as fh:
            for line in fh:
                stripped = line.strip()
                if not stripped:
                    continue
                records.append(RunRecord.model_validate_json(stripped))
    return records
