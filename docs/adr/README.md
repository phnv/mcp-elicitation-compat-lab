# Architecture Decision Records

Derived from the seed manifest (v0.4). Where they differ, the newest ADR wins. To change a decision, add a new ADR and mark the old one `Superseded by NNNN`.

| ADR | Decision | Status |
| --- | --- | --- |
| [0001](0001-mrtr-elicitation.md) | Elicitation over MRTR is the primary mechanism | Accepted |
| [0002](0002-no-sampling.md) | Sampling is out of scope | Superseded by 0012 |
| [0003](0003-dual-version-dual-transport.md) | Support both protocol versions and both transports from Phase 1 | Accepted |
| [0004](0004-deterministic-python-server.md) | Small deterministic server on Python and the official SDK | Accepted |
| [0005](0005-manual-client-testing.md) | Client testing is manual | Accepted |
| [0006](0006-evidence-model.md) | Only logged, versioned observations set a verdict | Accepted |
| [0007](0007-fallback-patterns.md) | Fallback patterns are tested as first-class | Accepted |
| [0008](0008-reusable-patterns-module.md) | Keep confirmation patterns separate from probes | Accepted |
| [0009](0009-testing-queue.md) | Client queue: least to most likely to fail | Accepted |
| [0010](0010-remote-exposure.md) | Restrict and authenticate remote exposure | Accepted |
| [0011](0011-guided-manual-testing.md) | Guided manual testing with `lab next` | Accepted |
| [0012](0012-model-request-and-instructed-action.md) | Model completion over MRTR replaces sampling; instructed action tested separately | Accepted |
| [0013](0013-github-actions-ci.md) | Minimal, read-only GitHub Actions CI | Accepted |