"""`lab matrix` and `lab check` commands (T047, ADR-0006, ADR-0013)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import jsonschema

from lab.matrix import (
    DEFAULT_MATRIX_PATH,
    render_compatibility_markdown,
    write_compatibility_markdown,
)
from lab.records import (
    DEFAULT_RUNS_DIR,
    RunRecord,
    read_run_records,
    scan_text_for_leaks,
    scan_value_for_leaks,
)

DEFAULT_SCHEMA_PATH = (
    Path(__file__).resolve().parents[3]
    / "specs"
    / "001-elicitation-compat-lab"
    / "contracts"
    / "run-record.schema.json"
)


def run_matrix(args: argparse.Namespace) -> int:
    """Regenerate `COMPATIBILITY.md` deterministically."""
    runs_dir = Path(args.runs_dir)
    output_path = Path(args.output)
    write_compatibility_markdown(runs_dir=runs_dir, output_path=output_path)
    print(f"Regenerated {output_path} from {runs_dir}")
    return 0


def check_evidence(
    *,
    runs_dir: Path = DEFAULT_RUNS_DIR,
    matrix_path: Path = DEFAULT_MATRIX_PATH,
    schema_path: Path = DEFAULT_SCHEMA_PATH,
) -> list[str]:
    """Validate run files against JSON Schema + Pydantic, check redaction, and detect drift."""
    errors: list[str] = []
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    validator = jsonschema.Draft202012Validator(schema)

    seen_run_ids: set[str] = set()
    if runs_dir.exists():
        for path in sorted(runs_dir.glob("*.jsonl")):
            for lineno, raw_line in enumerate(
                path.read_text(encoding="utf-8").splitlines(), start=1
            ):
                if not raw_line.strip():
                    continue
                # 1. Redaction scan on raw committed line
                leaks = scan_text_for_leaks(raw_line)
                if leaks:
                    errors.append(
                        f"{path}:{lineno}: unredacted secret/path detected: {', '.join(leaks)}"
                    )
                # 2. JSON + JSON Schema validation + decoded-value leak scan
                try:
                    parsed = json.loads(raw_line)
                except json.JSONDecodeError as exc:
                    errors.append(f"{path}:{lineno}: invalid JSON: {exc}")
                    continue
                decoded_leaks = sorted(set(scan_value_for_leaks(parsed)) - set(leaks))
                if decoded_leaks:
                    errors.append(
                        f"{path}:{lineno}: unredacted secret/path detected: "
                        f"{', '.join(decoded_leaks)}"
                    )
                schema_errs = sorted(validator.iter_errors(parsed), key=lambda e: list(e.path))
                for serr in schema_errs:
                    errors.append(f"{path}:{lineno}: schema violation: {serr.message}")
                # 3. Pydantic invariant validation + run_id uniqueness
                try:
                    rec = RunRecord.model_validate(parsed)
                except Exception as exc:
                    errors.append(f"{path}:{lineno}: model invariant violation: {exc}")
                    continue
                if rec.run_id in seen_run_ids:
                    errors.append(f"{path}:{lineno}: duplicate run_id {rec.run_id}")
                seen_run_ids.add(rec.run_id)

    # 4. Matrix drift check (only if records parsed cleanly)
    if not errors:
        records = read_run_records(runs_dir)
        expected_md = render_compatibility_markdown(records)
        if not matrix_path.exists():
            errors.append(f"Matrix file missing: {matrix_path} (run `uv run lab matrix`)")
        else:
            actual_md = matrix_path.read_text(encoding="utf-8")
            if actual_md != expected_md:
                errors.append(f"Matrix drift detected in {matrix_path} (run `uv run lab matrix`)")

    return errors


def run_check(args: argparse.Namespace) -> int:
    """CLI handler for `lab check`."""
    runs_dir = Path(args.runs_dir)
    matrix_path = Path(args.matrix)
    errors = check_evidence(runs_dir=runs_dir, matrix_path=matrix_path)
    if errors:
        for err in errors:
            print(f"ERROR: {err}", file=sys.stderr)
        return 1
    print("OK: run records valid, no redaction leaks, COMPATIBILITY.md up to date.")
    return 0
