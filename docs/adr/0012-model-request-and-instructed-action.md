# ADR-0012: Model completion over MRTR replaces sampling; instructed action is tested separately

- Status: Accepted
- Date: 2026-12-29
- Supersedes: ADR-0002
- Extends: ADR-0001, ADR-0007

## Context

Spec revision 2026-07-28 deprecates sampling (SEP-2577) and removes server-initiated requests in favor of Multi Round-Trip Requests (MRTR). The official C# SDK v2 refuses sampling on stateless servers and points to MRTR as the stateless alternative. Whether a given client's model answers a model-completion request returned through MRTR is unverified, so the lab must test it rather than assume it.

Separately, a common pattern (used by SpecKit) has the tool return instructions that make the model act, with no protocol request at all.

## Decision

Three terms, used the same way in every document:

- **Elicitation (MRTR):** the server asks the person through the client. Cases E01-E08. Primary subject.
- **Model request (MRTR):** the server asks the client to run one model completion and return text. Case C01. Replaces old sampling for this lab. The model's answer is untrusted: the server checks its structure only.
- **Instructed action (F5):** the tool result contains instructions for the model to answer or act, with no protocol request. Fallback pattern F5.

Not tested: the initialize-era `sampling/createMessage` request and anything that depends on it.

Probes discover what a client declares. The server sends a model request only if the client declares a model-completion capability. The capability name is not assumed; the probe records what the client actually sends and the lab maps it afterwards. Otherwise the result is `not_declared`.

## Consequences

- A model answer never counts as human confirmation. C01 and F5 results do not qualify for file writes, the same rule ADR-0007 applies to F1.
- Dayo Notes Writer must not use a model request or instructed action as the only confirmation before writing.
- The matrix shows C01 and F5 in separate columns from E cases, so a reader cannot mistake a model answer for a person's.
- Spec wording on the replacement may change; this ADR is revisited when the spec or SDK names a replacement explicitly.

## Alternatives considered

- Keep testing old sampling (rejected: deprecated, and may be removed).
- Drop model completion entirely (rejected: it is the path the owner's own tooling relies on, and the lab should show whether it works).
- Count instructed action as elicitation (rejected: the model can satisfy it alone).

## Revisit when

The spec names a replacement for sampling, an SDK changes its MRTR model-request behavior, or a probe shows a client declaring a capability the lab cannot map.
