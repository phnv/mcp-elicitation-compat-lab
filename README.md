# mcp-elicitation-compat-lab

A small, deterministic MCP probe server and guided manual test procedure that measure how real AI clients behave when a tool needs human input mid-call:

- **Elicitation over MRTR (`2026-07-28`)** — primary subject, with legacy `2025-11-25` (`elicitation/create`) compatibility checks (ADR-0001, ADR-0003).
- **Fallback patterns (`F1`–`F5`)** — for clients where elicitation is absent or broken (ADR-0007, ADR-0012).
- **Reusable confirmation patterns (`confirm_patterns`)** — isolated package with no dependency on the lab harness, intended for Dayo Notes Writer (ADR-0008).

> **Important testing boundary (ADR-0005):** Automated tests in `tests/` exercise the server only, using an in-process SDK client. Passing `pytest` and CI **says nothing about real AI client compatibility**. Every verdict in [COMPATIBILITY.md](./COMPATIBILITY.md) comes from manual runs performed by the owner.

> **Confirmation rule (ADR-0007, ADR-0012):** Only a person's answer counts as confirmation for file writes. Model-relayed answers (`F1`), MRTR model requests (`C01`), and instructed actions (`F5`) never qualify as human confirmation. Deprecated initialize-era `sampling/createMessage` is not tested.

## Setup (WSL / Linux)

Requires Python 3.12 and [`uv`](https://docs.astral.sh/uv/).

```bash
uv sync --frozen
```

Verify the local server and evidence checks:

```bash
uv run ruff check .
uv run ruff format --check .
uv run mypy src
uv run pytest
uv run lab check
```

## Running the server

Stdio (dual-era: serves both `2026-07-28` MRTR and `2025-11-25` legacy):

```bash
uv run lab serve --transport stdio
```

Streamable HTTP (mounts `/mcp` with fast `server/discover` and `/health`):

```bash
uv run lab serve --transport http --host 127.0.0.1 --port 8765
```

### Launching from Windows-side clients via `wsl.exe` (ADR-0004)

For Windows desktop clients that launch stdio MCP servers, invoke the WSL server with:

```json
{
  "mcpServers": {
    "elicitation-compat-lab": {
      "command": "wsl.exe",
      "args": [
        "-d",
        "Ubuntu",
        "--cd",
        "/home/<user>/projects/mcp-elicitation-compat-lab",
        "--",
        "uv",
        "run",
        "lab",
        "serve",
        "--transport",
        "stdio"
      ]
    }
  }
}
```

*(Replace `<user>` with your WSL username.)*

## MCP Inspector (Control Client — M1)

Follow [PROTOCOL.md](./PROTOCOL.md) for the guided control session.

### Option A: Streamable HTTP (recommended with `lab next`)

Start the guided CLI in a WSL terminal — it starts the local HTTP server automatically:

```bash
uv run lab next --client inspector --surface web --transport http
```

In MCP Inspector:
- **Transport Type:** Streamable HTTP
- **URL:** `http://127.0.0.1:8765/mcp`

### Option B: Stdio

In MCP Inspector:
- **Transport Type:** STDIO
- **Command:** `uv` (or `wsl.exe` from Windows using the snippet above)
- **Arguments:** `run lab serve --transport stdio`

## CLI commands

| Command | Purpose |
| --- | --- |
| `uv run lab next --client <name>` | Guided manual testing: resumes from records, prints exact paste prompts, waits for server observations (`x` / `h` / `q`), derives verdict, writes one JSONL line, regenerates `COMPATIBILITY.md` |
| `uv run lab serve --transport stdio\|http` | Start the MCP probe server |
| `uv run lab matrix` | Deterministically regenerate `COMPATIBILITY.md` from `results/runs/*.jsonl` |
| `uv run lab check` | Validate `results/runs/*.jsonl` against the JSON Schema, verify zero matrix drift, and scan for unredacted tokens or home paths (ADR-0013) |
| `uv run lab strategies` | Draft `confirm_patterns` strategies from evidence (implemented in M7) |

## Evidence & architecture

- `src/lab/` — low-level official `mcp` 2.x probe server, records store, verdict engine, matrix generator, CLI.
- `src/confirm_patterns/` — standalone reusable confirmation qualification & strategy module (zero imports from `lab`, enforced by AST test in CI).
- `results/runs/*.jsonl` — committed append-only evidence (one complete JSON line per run; tokens and home paths redacted before write).
- `.lab-staging/observations.jsonl` — gitignored ephemeral staging file written by the server and merged by `lab next`.
- `COMPATIBILITY.md` — generated automatically; never edit by hand.
- `docs/adr/` — accepted architectural decisions governing the lab.

