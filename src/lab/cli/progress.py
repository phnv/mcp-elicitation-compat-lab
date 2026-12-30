"""Progress and resume calculation from committed run records (T037, ADR-0011).

No state file is written: progress is derived directly from `results/runs/*.jsonl`.
"""

from __future__ import annotations

from collections.abc import Sequence

from lab.cases import CASES_BY_ID, CaseSpec
from lab.records import RunRecord, Transport, slugify_client


def _matches_row(
    record: RunRecord,
    *,
    client: str,
    surface: str,
    transport: Transport | None = None,
    protocol_version: str | None = None,
) -> bool:
    if slugify_client(record.client) != slugify_client(client):
        return False
    if record.surface.strip().lower() != surface.strip().lower():
        return False
    if transport is not None and record.transport is not None and record.transport != transport:
        return False
    if (
        protocol_version is not None
        and record.protocol_version is not None
        and record.protocol_version != protocol_version
    ):
        return False
    return True


def completed_cases_for_session(
    records: Sequence[RunRecord],
    *,
    client: str,
    surface: str,
    transport: Transport | None = None,
    protocol_version: str | None = None,
) -> dict[str, RunRecord]:
    """Return latest `RunRecord` per `case_id` matching the chosen client row."""
    latest: dict[str, RunRecord] = {}
    for rec in records:
        if not _matches_row(
            rec,
            client=client,
            surface=surface,
            transport=transport,
            protocol_version=protocol_version,
        ):
            continue
        prev = latest.get(rec.case_id)
        if prev is None or rec.date >= prev.date:
            latest[rec.case_id] = rec
    return latest


def next_pending_case(
    records: Sequence[RunRecord],
    cases: Sequence[CaseSpec],
    *,
    client: str,
    surface: str,
    transport: Transport | None = None,
    protocol_version: str | None = None,
    redo: str | None = None,
) -> tuple[CaseSpec | None, int, int]:
    """Return `(next_case, completed_count, total_count)`.

    If `redo` is supplied, return that specific case regardless of prior completion.
    """
    completed = completed_cases_for_session(
        records,
        client=client,
        surface=surface,
        transport=transport,
        protocol_version=protocol_version,
    )
    case_ids = {c.case_id for c in cases}
    done_count = sum(1 for cid in case_ids if cid in completed)
    total = len(cases)

    if redo is not None:
        if redo not in CASES_BY_ID:
            raise KeyError(f"Unknown case_id for --redo: {redo!r}")
        return (CASES_BY_ID[redo], done_count, total)

    for case in cases:
        if case.case_id not in completed:
            return (case, done_count, total)
    return (None, done_count, total)
