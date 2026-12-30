# Manual Test Protocol

> All client tests are run by hand by the owner (ADR-0005). Never launch or automate an IDE or chat app from tests or CI.
> Every verdict is recorded through `uv run lab next` so each run produces one immutable JSON line in `results/runs/<client-slug>.jsonl` and regenerates [COMPATIBILITY.md](./COMPATIBILITY.md) (ADR-0006, ADR-0011).

## M1 Control Session: MCP Inspector

Purpose: validate the probe server, staged observation matching, `x`/`h` failure recording, quit/resume, and matrix generation before testing real AI clients.

### 1. Start the guided session

In a WSL terminal at the repository root:

```bash
uv run lab next --client inspector --surface web --transport http
```

`lab next` starts the local Streamable HTTP server at `http://127.0.0.1:8765/mcp` automatically and prints progress (`[0/5]`) plus the exact prompt/arguments for the first pending case.

### 2. Connect MCP Inspector

1. Open MCP Inspector in your browser (`npx @modelcontextprotocol/inspector`).
2. Select **Streamable HTTP** and connect to `http://127.0.0.1:8765/mcp`.
3. Call `probe_capabilities` with `{}` once to inspect the negotiated protocol version (`2026-07-28` or `2025-11-25`) and declared capabilities.

### 3. Step through M1 cases

For each case printed by `lab next`:

| Case ID | Tool & Arguments | What to do in Inspector | Expected outcome |
| --- | --- | --- | --- |
| `E01_code` | `probe_elicitation` `{"case_id": "E01_code"}` | Type the 6-char code shown in the message, tick **Confirm**, submit | `action=accept`, `code_matched=true`, `works` |
| `E01_pure` | `probe_elicitation` `{"case_id": "E01_pure"}` | Tick **Confirm** and submit (no code field) | `action=accept`, `content_valid=true`, `works` |
| `E04_decline` | `probe_elicitation` `{"case_id": "E04_decline"}` | Click **Decline** | `action=decline`, counts as `works` (ADR-0011) |
| `E04_cancel` | `probe_elicitation` `{"case_id": "E04_cancel"}` | Dismiss / **Cancel** the dialog | `action=cancel`, counts as `works` (ADR-0011) |
| `F1` | `probe_fallback` `{"pattern_id": "F1"}`, then `submit_answer` `{"run_id": "<returned>", "answer": "yes"}` | Call both tools in sequence | `action=accept`, `works` (never counts as human confirmation) |

When the server receives the call, `lab next` automatically detects the observation in `.lab-staging/observations.jsonl`, prints the server-observed outcome, and asks:
1. *Did you see a form?* (or *Did you see the question or link?* for fallbacks)
2. *Did you answer it yourself?* (plus *Did the client or model skip you?* for fallbacks)
3. *Optional note* (press Enter to skip)
4. *Override verdict?* (press Enter to accept the derived verdict, or type a verdict and a required reason)

### 4. Verify `x`, `h`, and resume after quit (T051)

During the Inspector control session, verify all three harness controls:

- **Quit and resume (`q`):** After saving at least one case, press `q` at the `Press Enter for next case, or 'q' to quit` prompt. Re-run `uv run lab next --client inspector --surface web --transport http`. Confirm it resumes directly at the next unrecorded sub-case with zero duplicate records.
- **Nothing reached (`x`):** While waiting on a case (or using `--redo E01_code`), press `x` without calling the server and enter a short reason. Confirm a `source="nothing_reached"` record is saved with null server fields and your reason in `notes`.
- **Client hang (`h`):** While waiting on a case (or using `--redo E01_pure`), press `h` and enter a short reason. Confirm a `source="hang"` record is saved with null server fields.
- *(Re-run the real case afterwards with `--redo <case_id>` so the latest run reflects the real Inspector behavior.)*

### 5. Verify evidence integrity

After the session:

```bash
uv run lab check
```

Confirm exit code 0: all JSONL lines match `run-record.schema.json`, no tokens or home paths leaked, and `COMPATIBILITY.md` has zero drift.

---

*(M2 will extend this protocol with E02, E03, E05–E08, C01, and F2–F5; M3–M5 will add per-client sections for the real testing queue.)*

