"""Models for reusable confirmation strategies (ADR-0008).

Must import nothing from `lab`, no logging, and no client-specific modules.
"""

from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field


class Method(StrEnum):
    """Ways a tool can attempt to obtain confirmation or input."""

    ELICITATION = "elicitation"
    FORM_URL = "form_url"
    PREVIEW_COMMIT = "preview_commit"
    CONFIRM_LINK = "confirm_link"
    CLIENT_APPROVAL = "client_approval"
    MODEL_RELAY = "model_relay"
    MODEL_REQUEST = "model_request"
    INSTRUCTED_ACTION = "instructed_action"


class ClientStrategy(BaseModel):
    """Ordered confirmation strategy for one client surface (ADR-0008)."""

    model_config = ConfigDict(extra="forbid")

    client_key: str = Field(min_length=1)
    ordered_methods: list[Method]
    refuse_when: str = Field(min_length=1)
    evidence_run_ids: list[str] = Field(default_factory=list)
