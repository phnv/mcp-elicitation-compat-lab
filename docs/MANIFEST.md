# mcp-elicitation-compat-lab: Seed Manifest

> Development prompt for the IDE coding agent. Status: v0.4, 2026-12-29.

## 0. Your task

Build a small MCP server and a manual test procedure that show, with evidence, how real AI clients behave when a tool needs input from the person in the middle of a call:

- **Elicitation over MRTR** (primary).
- **Fallback patterns** for clients where elicitation fails (equally required).

Deliver Phase 1, then stop and show me the results.

**Testing boundary:** all client testing is done by me, by hand. Do not launch, drive or automate any IDE or chat app. Your automated tests cover only the server, using an in-process SDK client.

## 1. Final goal

Define elicitation and fallback patterns, generalized as far as possible, that plug seamlessly into IDEs and AI chat platforms.

The first consumer is Dayo Notes Writer, which confirms storage path and filename with the person before writing.

## 2. Protocol facts

Verify against the official spec and SDK docs before coding.

- Spec `2026-07-28`: instead of sending its own request, the server returns `input_required`, and the client repeats the call with the answers. This is **Multi Round-Trip Requests (MRTR)**, the delivery method for elicitation.
- Sampling (`sampling/createMessage`) is deprecated in this revision and is **not tested**. Its replacement, a model completion requested through MRTR, is tested as case C01 (see ADR-0012).
- `2025-11-25` and earlier use server-initiated `elicitation/create`. Keep this path as a compatibility check, because some clients still speak it.
- On `2026-07-28`, capabilities are declared on each request.
- The server serves both versions and answers `server/discover` quickly.

## 3. Research questions

For each client:

1. What protocol version and capabilities does it declare?
2. Does a person actually see the request?
3. Does the answer come back valid?
4. Does transport, protocol version or approval mode change the behavior?
5. How does it fail: no capability, instant `cancel`/`decline`, hang, empty or invalid content?
6. Which fallback works there, and can the model answer it without the person?

## 4. Principles

- **Declared is not working.**
- **Observed beats documented.** Only a logged run sets a verdict.
- **Every result is versioned:** client, version, OS, model, transport, protocol, date.
- **Deterministic server.** It calls no LLM API and no third-party service.
- **Patterns are separate from tests.** Put the confirmation logic in a module Dayo can reuse.
- **Minimal.** No database, no plugin system, no dashboard.

## 5. Stack

- Python, `uv`, official `mcp` SDK 2.x (read its current docs; do not write the API from memory), Pydantic.
- Linux/WSL, including Windows-side clients through `wsl.exe`.
- Transports: stdio and Streamable HTTP, both from Phase 1.

## 6. Server surface

| Tool | Purpose |
| --- | --- |
| `probe_capabilities` | Log and return protocol version, client name and version, declared capabilities |
| `probe_elicitation(case_id)` | Run one elicitation case |
| `probe_model_request(case_id)` | Run one model-completion case over MRTR (C01) |
| `probe_fallback(pattern_id)` | Run one fallback pattern |
| `submit_answer` | Complete a model-relayed round |
| `commit` | Complete a preview-then-commit round |

If a call does not declare `elicitation`, do not ask. Return a plain result saying so and log `not_declared`.

## 7. Elicitation cases

| ID | Case |
| --- | --- |
| E01 | One confirmation |
| E02 | String, integer, number, boolean, single-select, multi-select |
| E03 | Defaults and optional fields, including a cleared default and an unticked checkbox |
| E04 | Person declines; person cancels |
| E05 | Person answers after about 10, 80, 100 and 240 seconds |
| E06 | Two sequential rounds in one tool call |
| E07 | URL mode |
| E08 | E01 under auto-approve or autopilot mode |

Model-completion case, separate from elicitation:

| ID | Case |
| --- | --- |
| C01 | Server asks the client for one model completion through MRTR; the server checks the answer's structure, then retries and reports. Never counts as human confirmation. |

**Human-presence check:** the message shows a random short code and the form has a text field for typing it. A correct code is evidence that a person saw the request. Also run a pure-confirmation variant without it.

Treat an unchecked or missing boolean as "no". Never request secrets in a form.

## 8. Fallback patterns

| ID | Pattern | Can the model answer alone? |
| --- | --- | --- |
| F1 | Tool returns the question; the model asks in chat and calls `submit_answer` | Yes |
| F2 | Preview returns a one-time token; a separate `commit` call uses it | Yes, unless the client asks for approval |
| F3 | Tool returns a link to a confirmation page served by the lab; the person clicks | Not without browser or HTTP tools |
| F4 | `commit` is annotated as destructive, relying on the client's own tool approval prompt | Depends on client settings |
| F5 | Instructed action: the tool result tells the model to answer or act; no protocol request | Yes |

For each run, record whether the client or model skipped the person. For file writes, a pattern the model can satisfy alone is not a confirmation.

## 9. Testing queue

Ordered from **lowest to highest expected chance of failure**. These are estimates from docs and public issues (2026-12-29); none is tested.

| # | Client | What to expect |
| --- | --- | --- |
| 0 | MCP Inspector (control, not ranked) | Validate the server first |
| 1 | **Claude Code** (terminal, Desktop Code tab, VS Code extension 2.1.346+) | Documented; works with servers added directly |
| 2 | VS Code (GitHub Copilot) | Form and URL documented; check Autopilot |
| 3 | Open WebUI | Recent dialog for both protocol versions; needs HTTP |
| 4 | **Claude Desktop** (stdio + remote HTTP) | Local stdio probe (not promised by docs) and remote HTTPS connectors on `2026-07-28` |
| 5 | **Claude.ai** (web/mobile, remote HTTP) | Documented for remote servers on `2026-07-28`; needs public HTTPS |
| 6 | **LibreChat** | Support just landed; use a recent build and check `protocol: auto` |
| 7 | **Antigravity** (CLI, then app and IDE) | Declares it; reported cancel, empty-content and missing-property bugs |
| 8 | **OpenClaw** | Declares nothing by default; delivery to chat channels is unreliable |

Bold = mandatory. Claude Desktop and Claude.ai are tested as separate clients.

## 10. Results

One JSON line per run in `results/runs/*.jsonl`:

`run_id, date, case_id, client, client_version, surface, os, model, transport, protocol_version, declared_capabilities, request_sent, ui_rendered, action, content_valid, code_matched, human_answered, elapsed_ms, error, verdict, notes`

Verdicts: `works`, `partial`, `declared_but_broken`, `not_declared`, `not_testable`, `untested`.

A script generates `COMPATIBILITY.md` (client x case) from the run files. Redact tokens and home paths before committing.

### Guided manual testing

One command per session, left open in a WSL terminal: `uv run lab next --client <name>`.

1. It resumes at the first case or pattern without a recorded result, and shows progress.
2. It starts the HTTP server if the client needs it. Stdio clients start the server themselves.
3. It prints the exact prompt to paste into the client, then waits for the matching run.
4. When the run arrives it shows the outcome and asks: did you see a form (or question, or link)? Did you answer it yourself? Optional note.
5. It saves, regenerates the matrix and offers the next case (Enter to continue, `q` to quit).

While waiting, `x` records that nothing reached the server (with a reason) and `h` records a client hang. I never type a run ID or edit JSON.

The CLI derives the verdict from the record and the case's expected outcome (a requested decline counts as success), and lets me override it.

## 11. Roadmap

1. **Server and control.** `probe_capabilities`, E01, E04, F1, both protocol versions, stdio and HTTP, logging, `lab next`, matrix generator.
2. **Local clients.** Queue steps 1-2, remaining elicitation cases and fallbacks.
3. **HTTP and remote clients.** Steps 3-6. For Claude Desktop (remote connector) and Claude.ai, expose over HTTPS with authentication, probe tools only, and close the tunnel after each session.
4. **Agent clients.** Steps 7-8.
5. **Messaging delivery.** Test whether a question and its answer make the round trip through Telegram and WhatsApp (starting through OpenClaw): native elicitation, text relay (F1), and link (F3, which needs a URL the phone can reach). Check sender identity so only I can answer.
6. **Patterns.** A documented, reusable confirmation strategy: what to try first per client, what to fall back to, and when to refuse the write.

## 12. Prior art (check licenses before reusing code)

- https://github.com/cedrinoalessio-jpg/elicitation-probe
- https://github.com/bombless/test-mcp
- https://github.com/linuxrrze/mcp-feature-test
- https://github.com/apify/mcp-client-capabilities
- https://pypi.org/project/askthru/ (model-relayed fallback)
- https://www.elicitly.ai/docs/elicitation/support-matrix/
- https://claude.com/docs/connectors/building/elicitation
- https://github.com/LibreChat-AI/LibreChat/pull/21826

## 13. Deliverables

`README.md` (setup and a config snippet per client), `PROTOCOL.md` (manual test script, about 10 minutes per client), server code, tests, `results/`, `COMPATIBILITY.md`.

## 14. Phase 1 is done when

- One command starts the server, over stdio or HTTP, for both protocol versions.
- The automated tests complete E01, E04 and F1.
- Each run writes a valid JSON line and the matrix regenerates.
- A missing capability ends in a clear result, not a crash or hang.
- `lab next` guides me through the Inspector control, including `x`, `h` and resume after quitting.
- `PROTOCOL.md` describes that manual session.

## 15. Out of scope

Sampling (deprecated; ADR-0012 defines what is tested instead), integration with Dayo Notes Writer, RAG, MCP Apps UI, tasks, roots, and any automation of client apps.
