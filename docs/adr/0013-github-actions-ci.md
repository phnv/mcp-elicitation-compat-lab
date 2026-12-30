# ADR-0013: Minimal, read-only GitHub Actions CI

- Status: Accepted
- Date: 2026-12-29
- Source: owner design review

## Context

The repository is public and must keep its deterministic server tests (ADR-0005), generated evidence matrix and redaction rules (ADR-0006), and reusable patterns module boundary (ADR-0008) intact as changes land. CI should stay minimal (ADR-0004) and avoid automating real AI clients.

## Decision

Run one read-only GitHub Actions workflow (`.github/workflows/ci.yml`) with a single job on `ubuntu-latest` and Python 3.12, triggered on pushes to `main`, pull requests, and `workflow_dispatch` (with PR concurrency cancel-in-progress). After one `uv sync --frozen`, it runs in sequence:

- `ruff check` and `ruff format --check`
- `mypy` (with Pydantic plugin)
- `uv run pytest` (in-process server tests and a lightweight AST/import test enforcing ADR-0008)
- Evidence and hygiene checks: validate `results/runs/*.jsonl`, fail on `COMPATIBILITY.md` drift, and scan for unredacted home paths and lab tokens (paired with GitHub's built-in secret scanning)

Set `permissions: contents: read`, pin third-party actions by full commit SHA, and enable Dependabot for `github-actions` only. Roll out lint, `mypy` and smoke tests in M0; wire evidence, matrix and redaction checks in M1. Defer release and publishing workflows until M7.

## Consequences

- `COMPATIBILITY.md` is regenerated locally and committed; CI never pushes bot commits.
- Python and `uv.lock` updates stay manual so upstream `mcp` SDK 2.x changes do not disrupt mid-testing runs.
- Passing CI verifies server, schema, boundary and redaction rules only — never client compatibility (ADR-0005).
- Zero extra third-party linters or scanner actions are required.

## Alternatives considered

Multi-OS or multi-Python matrix (unnecessary for a WSL-targeted minimal lab); auto-committing `COMPATIBILITY.md` from CI (requires write permissions); Dependabot for `uv` (risks mid-testing SDK churn); dedicated architecture or secret-scanning tools (`import-linter`, `gitleaks`).

## Revisit when

The reusable patterns module is packaged for Dayo Notes Writer in M7, or cross-platform/multi-Python support becomes a requirement.

