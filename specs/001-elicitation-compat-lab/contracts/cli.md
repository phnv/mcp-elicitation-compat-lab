# Contract: `lab` CLI

Entry point via `uv run lab ...` (ADR-0011). The owner never types a run ID or edits JSON.

## `lab next --client <name> [--surface S] [--transport stdio|http] [--protocol V]`

1. Compute the client row and progress from records; resume at the first sub-case with no assessment (clarification 2: latest run wins on re-test; `--redo <case>` re-runs one).
2. Start the HTTP server if `needs_http` for the case (or client requires it); stdio clients start the server themselves.
3. Print: progress (`n/total`), the exact prompt to paste, config reminders (e.g., close the tunnel after a remote session, ADR-0010).
4. Wait for the matching staged observation in `.lab-staging/observations.jsonl` (client name + case + timestamp ≥ prompt shown). Keys while waiting: `x` = nothing reached the server (asks reason), `h` = client hang.
5. On arrival show the outcome, then ask: *Did you see a form/question/link?* *Did you answer it yourself?* and an optional note. For fallbacks also: *Did the client or model skip you?* (ADR-0006).
6. Derive the verdict, show it, offer override (reason required for override and for `not_testable`).
7. Merge observation + assessment and append one `RunRecord` line to `results/runs/<client-slug>.jsonl`, regenerate `COMPATIBILITY.md`, then Enter = next, `q` = quit. Quit/restart loses nothing.

Exit codes: 0 normal; 2 invalid arguments; 3 server could not start.

## Other commands

| Command | Purpose |
|---|---|
| `lab matrix` | Regenerate `COMPATIBILITY.md` from records; deterministic output |
| `lab check` | Validate run files against the schema, verify matrix drift, scan for unredacted tokens and home paths (same checks as CI, ADR-0013) |
| `lab serve --transport stdio\|http [--remote]` | Start the server; `--remote` requires a bearer token and probe-only tools (ADR-0010) |
| `lab strategies` | Draft `confirm_patterns` strategy data from `COMPATIBILITY.md` records for owner approval in M7 (ADR-0008) |

## Non-goals

No client launching or automation of any kind (ADR-0005).

