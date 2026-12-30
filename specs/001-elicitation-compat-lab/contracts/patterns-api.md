# Contract: `confirm_patterns` (reusable module)

Imports nothing from `lab`, no logging or probe code, no client-specific branches (ADR-0008). Enforced by an AST/import test in CI (ADR-0013).

```python
class Method(StrEnum):      # ways to obtain confirmation
    ELICITATION, FORM_URL, PREVIEW_COMMIT, CONFIRM_LINK, CLIENT_APPROVAL,
    MODEL_RELAY, MODEL_REQUEST, INSTRUCTED_ACTION

def qualifies_for_write(method: Method, *, client_forces_approval: bool = False,
                        model_has_http_tools: bool = True) -> bool: ...
    # ELICITATION/FORM_URL -> True; PREVIEW_COMMIT -> client_forces_approval;
    # CONFIRM_LINK -> not model_has_http_tools; CLIENT_APPROVAL -> client_forces_approval;
    # MODEL_RELAY / MODEL_REQUEST / INSTRUCTED_ACTION -> False (ADR-0007, 0012)

class ClientStrategy(BaseModel):
    client_key: str
    ordered_methods: list[Method]     # first choice, then fallbacks
    refuse_when: str                  # plain-language refusal condition
    evidence_run_ids: list[str]       # M7: required non-empty

def choose(strategy: ClientStrategy, available: set[Method], **ctx) -> Method | None:
    """First qualifying method, or None => refuse the write."""
```

Rules: `choose` never returns a non-qualifying method; with no qualifying method it returns `None` (refuse). Strategies are data loaded from a file the M7 step generates from the matrix.

