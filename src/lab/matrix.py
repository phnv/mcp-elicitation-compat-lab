"""Deterministic `COMPATIBILITY.md` matrix generator (T046, ADR-0006, ADR-0012)."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from lab.cases import (
    ALL_PARENTS,
    ELICITATION_PARENTS,
    FALLBACK_PARENTS,
    MODEL_ONLY_PARENTS,
    subcases_for_parent,
)
from lab.records import (
    DEFAULT_RUNS_DIR,
    RunRecord,
    Verdict,
    read_run_records,
    slugify_client,
)
from lab.verdict import collapse_parent_verdict

DEFAULT_MATRIX_PATH = Path("COMPATIBILITY.md")


@dataclass(frozen=True)
class MatrixCell:
    """Effective verdict and supporting run IDs for one parent column."""

    verdict: Verdict
    run_ids: tuple[str, ...]
    run_file: str


@dataclass(frozen=True)
class MatrixRow:
    """One compatibility matrix row keyed by `(client, surface, transport, protocol_version)`."""

    client: str
    surface: str
    transport: str
    protocol_version: str
    cells: dict[str, MatrixCell]


def build_matrix_rows(records: Sequence[RunRecord]) -> list[MatrixRow]:
    """Group records by `(client, surface, transport, protocol_version)` and collapse parents."""
    grouped: dict[tuple[str, str, str, str], dict[str, RunRecord]] = {}
    for rec in records:
        key = (
            rec.client,
            rec.surface,
            rec.transport.value if rec.transport is not None else "unknown",
            rec.protocol_version or "unknown",
        )
        per_case = grouped.setdefault(key, {})
        prev = per_case.get(rec.case_id)
        if prev is None or rec.date >= prev.date:
            per_case[rec.case_id] = rec

    rows: list[MatrixRow] = []
    for key in sorted(grouped.keys(), key=lambda k: tuple(p.lower() for p in k)):
        client, surface, transport, protocol_version = key
        per_case = grouped[key]
        run_file = f"results/runs/{slugify_client(client)}.jsonl"
        cells: dict[str, MatrixCell] = {}
        for parent in ALL_PARENTS:
            subs = subcases_for_parent(parent)
            sub_verdicts: list[Verdict] = []
            run_ids: list[str] = []
            for sub in subs:
                latest = per_case.get(sub.case_id)
                if latest is None:
                    sub_verdicts.append(Verdict.UNTESTED)
                else:
                    sub_verdicts.append(latest.verdict)
                    run_ids.append(latest.run_id)
            cells[parent] = MatrixCell(
                verdict=collapse_parent_verdict(sub_verdicts),
                run_ids=tuple(run_ids),
                run_file=run_file,
            )
        rows.append(
            MatrixRow(
                client=client,
                surface=surface,
                transport=transport,
                protocol_version=protocol_version,
                cells=cells,
            )
        )
    return rows


def _format_cell(cell: MatrixCell) -> str:
    if cell.verdict is Verdict.UNTESTED or not cell.run_ids:
        return Verdict.UNTESTED.value
    links = ", ".join(f"[`{rid}`]({cell.run_file})" for rid in cell.run_ids)
    return f"{cell.verdict.value} ({links})"


def _render_table(rows: Sequence[MatrixRow], columns: Sequence[str]) -> list[str]:
    header = ["Client", "Surface", "Transport", "Protocol", *columns]
    lines = [
        "| " + " | ".join(header) + " |",
        "| " + " | ".join("---" for _ in header) + " |",
    ]
    if not rows:
        empty = ["_No runs recorded yet_", "", "", "", *("" for _ in columns)]
        lines.append("| " + " | ".join(empty) + " |")
        return lines

    for row in rows:
        values = [
            row.client,
            row.surface,
            row.transport,
            row.protocol_version,
            *(_format_cell(row.cells[col]) for col in columns),
        ]
        lines.append("| " + " | ".join(values) + " |")
    return lines


def render_compatibility_markdown(records: Sequence[RunRecord]) -> str:
    """Render deterministic `COMPATIBILITY.md` content from `RunRecord` sequence."""
    rows = build_matrix_rows(records)
    lines: list[str] = [
        "<!-- Generated automatically by `uv run lab matrix`. Do not edit by hand. -->",
        "",
        "# Compatibility Matrix",
        "",
        "> **Generated automatically** from `results/runs/*.jsonl` — **do not edit by hand**.",
        "> Every verdict is derived from recorded manual runs (ADR-0006, ADR-0011).",
        "> Automated server tests verify server behavior only and never populate "
        "this matrix (ADR-0005).",
        "",
        "## Elicitation (MRTR / Legacy)",
        "",
        *_render_table(rows, ELICITATION_PARENTS),
        "",
        "## Model Answers — Never Human Confirmation",
        "",
        "> **Important (ADR-0012):** `C01` (MRTR model request) and `F5` (instructed action) "
        "produce model answers and **never count as human confirmation** for file writes.",
        "",
        *_render_table(rows, MODEL_ONLY_PARENTS),
        "",
        "## Human-Facing Fallbacks (F1–F4)",
        "",
        "> Note (ADR-0007): `F1` (model relay) never qualifies as human confirmation. "
        "`F2`/`F4` qualify only when the client forces approval; `F3` qualifies only when "
        "the model cannot fetch HTTP URLs.",
        "",
        *_render_table(rows, FALLBACK_PARENTS),
        "",
    ]
    return "\n".join(lines)


def write_compatibility_markdown(
    *,
    runs_dir: Path = DEFAULT_RUNS_DIR,
    output_path: Path = DEFAULT_MATRIX_PATH,
) -> str:
    """Read committed records, write `COMPATIBILITY.md`, and return its exact text."""
    records = read_run_records(runs_dir)
    content = render_compatibility_markdown(records)
    output_path.write_text(content, encoding="utf-8")
    return content
