<!-- Generated automatically by `uv run lab matrix`. Do not edit by hand. -->

# Compatibility Matrix

> **Generated automatically** from `results/runs/*.jsonl` — **do not edit by hand**.
> Every verdict is derived from recorded manual runs (ADR-0006, ADR-0011).
> Automated server tests verify server behavior only and never populate this matrix (ADR-0005).

## Elicitation (MRTR / Legacy)

| Client | Surface | Transport | Protocol | E01 | E02 | E03 | E04 | E05 | E06 | E07 | E08 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| _No runs recorded yet_ |  |  |  |  |  |  |  |  |  |  |  |

## Model Answers — Never Human Confirmation

> **Important (ADR-0012):** `C01` (MRTR model request) and `F5` (instructed action) produce model answers and **never count as human confirmation** for file writes.

| Client | Surface | Transport | Protocol | C01 | F5 |
| --- | --- | --- | --- | --- | --- |
| _No runs recorded yet_ |  |  |  |  |  |

## Human-Facing Fallbacks (F1–F4)

> Note (ADR-0007): `F1` (model relay) never qualifies as human confirmation. `F2`/`F4` qualify only when the client forces approval; `F3` qualifies only when the model cannot fetch HTTP URLs.

| Client | Surface | Transport | Protocol | F1 | F2 | F3 | F4 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| _No runs recorded yet_ |  |  |  |  |  |  |  |
