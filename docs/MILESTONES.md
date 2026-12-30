# Milestones

`mcp-elicitation-compat-lab`. Each milestone starts when the one before meets its exit criteria. Decisions are in [`adr/`](adr/README.md).

| ID | Milestone | Who |
| --- | --- | --- |
| M0 | Scaffold and verify | Coding agent |
| M1 | Server core and control (manifest Phase 1) | Coding agent; you run the Inspector |
| M2 | All cases and fallbacks | Coding agent |
| M3 | Local clients | You |
| M4 | HTTP and remote clients | You |
| M5 | Agent clients | You |
| M6 | Messaging delivery | Coding agent and you |
| M7 | Generalized patterns | Coding agent drafts; you approve |

## M0: Scaffold and verify

ADRs: 0004, 0012

**Work**

- Repo `mcp-elicitation-compat-lab`, `uv` project, layout for server, patterns, tests, results, docs
- Check protocol facts against the official spec and SDK docs; note any difference

**Exit criteria**

- [ ] Server starts
- [ ] Differences from the manifest are reported, with a new ADR if a decision changes

## M1: Server core and control (manifest Phase 1)

ADRs: 0001, 0003, 0006, 0008, 0011

**Work**

- `probe_capabilities`, E01, E04, F1, `submit_answer`
- Both protocol versions, stdio and HTTP
- JSONL logging, `lab next` guided CLI, matrix generator
- In-process tests, `README.md`, `PROTOCOL.md`

**Exit criteria**

- [ ] Tests pass for E01, E04 and F1
- [ ] Missing capability gives a clear result, no hang
- [ ] Matrix regenerates from run files
- [ ] You completed the Inspector control with `lab next`
- [ ] `x`, `h` and resume after quitting work
- [ ] You judge the flow light enough to use
- [ ] **Stop: you review before M2**

## M2: All cases and fallbacks

ADRs: 0006, 0007, 0008

**Work**

- E02, E03, E05-E08, C01
- F2, F3 (with confirmation page), F4, F5, `commit`
- Extend `PROTOCOL.md`

**Exit criteria**

- [ ] Every case and pattern has a server test
- [ ] The page accepts each link once and expires it

## M3: Local clients

ADRs: 0005, 0009

**Work**

- Claude Code, then VS Code
- Config snippet per client; E cases and F patterns

**Exit criteria**

- [ ] Both have logged runs and a verdict per case (`untested` allowed, with a reason)
- [ ] Harness problems found are fixed before M4

## M4: HTTP and remote clients

ADRs: 0003, 0009, 0010

**Work**

- Open WebUI, Claude Desktop (local stdio and remote HTTP), Claude.ai (remote HTTP), LibreChat (recent build, `protocol: auto`)
- Authentication and HTTPS tunnel for Claude.ai and Claude Desktop remote connectors

**Exit criteria**

- [ ] Claude Desktop, Claude.ai and LibreChat have verdicts
- [ ] Tunnel closed after each session

## M5: Agent clients

ADRs: 0007, 0009

**Work**

- Antigravity (CLI, then app and IDE)
- OpenClaw, with default settings and with MCP Apps enabled

**Exit criteria**

- [ ] Both have verdicts
- [ ] Each failing case has a fallback result

## M6: Messaging delivery

ADRs: 0007, 0010

**Work**

- Telegram and WhatsApp round trip, starting through OpenClaw
- Native elicitation, text relay (F1) and link (F3)
- Accept answers only from your sender identity

**Exit criteria**

- [ ] Each app and method has a verdict
- [ ] A phone can reach the link, or F3 is logged `not_testable`

## M7: Generalized patterns

ADRs: 0007, 0008

**Work**

- Strategy per client: first choice, fallback, when to refuse the write
- Document the module's interface and a Dayo recommendation

**Exit criteria**

- [ ] Every mandatory client has a path or an explicit refusal
- [ ] Each recommendation points to run IDs
