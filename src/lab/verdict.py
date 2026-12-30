"""Deterministic verdict derivation from observation + owner assessment (ADR-0006, 0011, 0012)."""

from __future__ import annotations

from lab.cases import CaseSpec
from lab.records import Action, RunSource, StagedObservation, Verdict


def _has_elicitation_capability(declared: dict[str, object]) -> bool:
    return bool(declared.get("elicitation") is not None)


def derive_verdict(
    case: CaseSpec,
    obs: StagedObservation | None,
    *,
    source: RunSource = RunSource.RUN,
    ui_rendered: bool | None = None,
    human_answered: bool | None = None,
    fallback_skipped_person: bool | None = None,
) -> Verdict:
    """Derive a verdict per data-model.md 'Verdict derivation'.

    - `x` (`nothing_reached`) or `h` (`hang`) -> `declared_but_broken` unless owner overrides.
    - Requested decline/cancel counts as `works` when UI rendered and expected action observed.
    - C01 and F1-F5 never count as human confirmation, but their protocol/fallback execution
      still derives `works` / `not_declared` / `declared_but_broken`.
    """
    _ = human_answered, fallback_skipped_person  # recorded on RunRecord; qualification is separate

    if source in (RunSource.NOTHING_REACHED, RunSource.HANG) or obs is None:
        return Verdict.DECLARED_BUT_BROKEN

    if case.kind == "elicitation":
        if not _has_elicitation_capability(obs.declared_capabilities):
            return Verdict.NOT_DECLARED
        if obs.error is not None or not obs.request_sent:
            return Verdict.DECLARED_BUT_BROKEN
        if obs.action.value != case.expected_action:
            return Verdict.DECLARED_BUT_BROKEN
        if ui_rendered is not True:
            return Verdict.DECLARED_BUT_BROKEN
        if obs.action is Action.ACCEPT:
            if obs.content_valid is not True:
                return Verdict.DECLARED_BUT_BROKEN
            if case.has_human_code and obs.code_matched is not True:
                return Verdict.DECLARED_BUT_BROKEN
        return Verdict.WORKS

    if case.kind == "model_request":
        if obs.model_capability_seen is None and not obs.request_sent:
            return Verdict.NOT_DECLARED
        if (
            obs.request_sent
            and obs.error is None
            and obs.action is Action.ACCEPT
            and obs.content_valid is True
        ):
            return Verdict.WORKS
        return Verdict.DECLARED_BUT_BROKEN

    # Fallback patterns (F1-F5)
    if obs.error is None and obs.action is Action.ACCEPT and obs.content_valid is not False:
        return Verdict.WORKS
    return Verdict.DECLARED_BUT_BROKEN


def collapse_parent_verdict(sub_verdicts: list[Verdict]) -> Verdict:
    """Collapse sub-case verdicts (e.g. E01_code + E01_pure) into one parent cell verdict.

    - All untested -> untested.
    - Only one distinct non-untested verdict (and no untested if all run) -> that verdict,
      except mixed works + non-works -> partial.
    """
    tested = [v for v in sub_verdicts if v is not Verdict.UNTESTED]
    if not tested:
        return Verdict.UNTESTED
    unique = set(tested)
    if len(unique) == 1 and len(tested) == len(sub_verdicts):
        return tested[0]
    if Verdict.WORKS in unique:
        return Verdict.PARTIAL
    if len(unique) == 1:
        return tested[0]
    return Verdict.PARTIAL
