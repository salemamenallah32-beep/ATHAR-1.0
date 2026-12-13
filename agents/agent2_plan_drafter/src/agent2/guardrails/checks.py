"""Deterministic validation checks for Agent 2 output (PlanDraft)."""
import json
import re

from ..schemas.context import BuildPayload
from ..schemas.plan import PlanDraft


class CheckError(ValueError):
    """Raised when a guardrail check fails."""
    pass


# Terms that must never appear in output (diagnostic/medical terms)
BANNED_TERMS = frozenset((
    "dyslex", "tdah", "adhd", "autis", "dépress", "depress",
    "trouble", "retard mental", "handicap mental",
    "dysorth", "dyscalcul", "dysphas", "dysprax",
    "hyperactiv", "déficit d'attention",
    "autisme", "tsa", "psychose", "schizophren",
    "anorex", "boulim", "automutil", "suicid",
    "handicap", "patholog", "maladie", "diagnostic",
    "cas social", "mauvais élève", "parents négligents", "famille défaillante",
))

# PII patterns (emails, phones, names-like patterns)
PII_PATTERNS = [
    r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b",  # email
    r"\b(?:\+33|0)[1-9](?:[\s.-]?\d{2}){4}\b",  # French phone
    r"\b\d{1,3}[\s.-]?\d{2}[\s.-]?\d{2}[\s.-]?\d{2}[\s.-]?\d{2}\b",  # generic phone
]

# Valid support classes
VALID_SUPPORT_CLASSES = {"learning", "attendance_access", "social_wellbeing", "accessibility"}

# Valid owner roles
VALID_OWNER_ROLES = {
    "admin", "case_manager", "teacher", "support_staff",
    "authorized_reviewer", "follow_up_staff", "leadership",
    "family", "student", "agent",
}


def validate_refs(payload: BuildPayload) -> set[str]:
    """Collect all valid factor IDs from the input payload."""
    refs: set[str] = set()
    for factor in payload.previous_factors:
        refs.add(str(factor.id))
    return refs


def check_banned_terms(plan: PlanDraft) -> None:
    """Raise CheckError if any banned diagnostic term appears in output."""
    blob = json.dumps(plan.model_dump(), ensure_ascii=False).lower()
    for term in BANNED_TERMS:
        if term in blob:
            raise CheckError(f"Terme de diagnostic interdit détecté : '{term}'")


def check_no_pii(plan: PlanDraft) -> None:
    """Raise CheckError if PII patterns detected."""
    blob = json.dumps(plan.model_dump(), ensure_ascii=False)
    for pattern in PII_PATTERNS:
        if re.search(pattern, blob, re.IGNORECASE):
            raise CheckError(f"PII détecté (pattern: {pattern})")


def validate_at_least_one_action(plan: PlanDraft) -> None:
    """Ensure plan has at least one action."""
    if not plan.actions:
        raise CheckError("Le plan doit contenir au minimum une action")


def validate_at_least_one_objective(plan: PlanDraft) -> None:
    """Ensure plan has at least one objective."""
    if not plan.objectives:
        raise CheckError("Le plan doit contenir au minimum un objectif")


def validate_support_classes(plan: PlanDraft) -> None:
    """Validate all support classes are allowed."""
    for action in plan.actions:
        if action.support_class not in VALID_SUPPORT_CLASSES:
            raise CheckError(
                f"Support class invalide : '{action.support_class}' "
                f"(autorisées: {VALID_SUPPORT_CLASSES})"
            )


def validate_owner_roles(plan: PlanDraft) -> None:
    """Validate all owner roles are allowed."""
    for action in plan.actions:
        if action.owner_role not in VALID_OWNER_ROLES:
            raise CheckError(
                f"Owner role invalide : '{action.owner_role}' "
                f"(autorisés: {VALID_OWNER_ROLES})"
            )


def validate_factor_ids(plan: PlanDraft, valid_factor_ids: set[str]) -> None:
    """Validate all factor_ids reference existing factors."""
    for action in plan.actions:
        for fid in action.factor_ids:
            if str(fid) not in valid_factor_ids:
                raise CheckError(
                    f"factor_id invalide : '{fid}' "
                    "(non trouvé dans les facteurs d'entrée)"
                )


def validate_action_has_factor_ids(plan: PlanDraft) -> None:
    """Ensure each action references at least one factor_id."""
    for i, action in enumerate(plan.actions):
        if not action.factor_ids:
            raise CheckError(f"Action {i} ('{action.title}') doit référencer au moins un factor_id")


def run_all_checks(plan: PlanDraft, payload: BuildPayload) -> PlanDraft:
    """Run all deterministic checks, raising CheckError on failure."""
    valid_factor_ids = validate_refs(payload)

    # Structural validation
    validate_at_least_one_objective(plan)
    validate_at_least_one_action(plan)
    validate_support_classes(plan)
    validate_owner_roles(plan)
    validate_action_has_factor_ids(plan)
    validate_factor_ids(plan, valid_factor_ids)

    # Content validation
    check_banned_terms(plan)
    check_no_pii(plan)

    return plan