# Quickstart: validation scenarios

Validation guide only; implementation lives in `tasks.md`. Commands assume WSL in the repo root.

## Prerequisites

- `uv` installed; Python 3.12; `uv sync --frozen` run (ADR-0013).
- M0 done: protocol/SDK facts verified in [research.md](./research.md).

## Scenario 1: automated server checks (agent runnable, ADR-0005)

```bash
uv run ruff check && uv run ruff format --check && uv run mypy
uv run pytest
uv run lab check
```

Expect: all pass; tests cover E01, E04, F1 (M1) and every case and pattern (M2); `confirm_patterns` imports nothing from `lab`. This says nothing about client compatibility.

## Scenario 2: missing capability (SC-006)

An in-process client without elicitation calls `probe_elicitation`. Expect a plain result, an observation with `not_declared`, under 5 s.

## Scenario 3: control client with the guided command (owner, M1)

```bash
uv run lab next --client inspector --surface web --transport http
```

Expect: progress shown; the prompt printed; Inspector call detected; two yes/no questions; matrix regenerated; `x`, `h`, and quit/restart resume verified (see [cli contract](./contracts/cli.md)).

## Scenario 4: matrix reproducibility (SC-004)

```bash
uv run lab matrix && git diff --exit-code COMPATIBILITY.md
```

Expect no diff; C01 and F5 in the separate group.

## Scenario 5: F3 one-time link (M2)

In-process test: first POST accepted, second and post-expiry refused (ADR-0007).

## Scenario 6: remote exposure (owner, M4)

Start `lab serve --transport http --remote`; unauthenticated request refused; after the session stop the tunnel and confirm the address no longer answers (ADR-0010, SC-012).

