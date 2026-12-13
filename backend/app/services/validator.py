"""Validateur de plan, partie déterministe (phase 7, « rules first »).

Porte technique, pas une décision : il signale, l'humain décide au verrou 3.
La vérification LLM de cohérence (optionnelle) peut être ajoutée via POST /plans/{id}/validation-report.
"""
from __future__ import annotations

import re
from datetime import date, timedelta

from sqlmodel import Session, select

from ..models import Action, Factor, Match, Plan, Resource

# Termes de diagnostic ou stigmatisants interdits dans un plan (FR / EN, extensible).
FORBIDDEN_TERMS = [
    r"diagnos", r"dyslex", r"dyspra", r"tdah", r"\badhd\b", r"autis", r"handicap[ée]",
    r"d[ée]pressi", r"trouble (mental|psychique|de l'apprentissage)", r"paresseu", r"\blazy\b",
    r"fain[ée]ant", r"d[ée]ficien", r"retard[ée] mental", r"sanction", r"exclu(re|sion)",
]
_FORBIDDEN = re.compile("|".join(FORBIDDEN_TERMS), re.IGNORECASE)
RESOURCE_MAX_AGE_DAYS = 365


def _check(rule_id: str, passed: bool, message: str, action_id: int | None = None) -> dict:
    return {"rule_id": rule_id, "passed": passed, "message": message, "action_id": action_id}


def validate_plan(session: Session, plan: Plan, today: date | None = None) -> dict:
    today = today or date.today()
    actions = session.exec(select(Action).where(Action.plan_id == plan.id)).all()
    matches = session.exec(select(Match).where(Match.plan_id == plan.id)).all()
    validated = {f.id: f for f in session.exec(
        select(Factor).where(Factor.case_id == plan.case_id, Factor.active == True,  # noqa: E712
                             Factor.validated == True)).all()}  # noqa: E712
    checks: list[dict] = []

    # R1 champs obligatoires
    checks.append(_check("R1_required_fields", bool(plan.objectives) and bool(actions),
                         "Le plan a au moins un objectif et une action"
                         if plan.objectives and actions else "Objectif ou action manquant"))

    for a in actions:
        # R2 responsable + échéance
        ok = bool(a.owner_role and (a.owner_name or "").strip()) and a.due_date is not None
        checks.append(_check("R2_owner_and_due_date", ok,
                             "Responsable et échéance présents" if ok
                             else f"Action « {a.title} » : responsable nommé ou échéance manquant", a.id))
        if a.due_date and a.due_date < today:
            checks.append(_check("R2b_due_date_future", False,
                                 f"Action « {a.title} » : échéance déjà passée", a.id))
        # R3 indicateur mesurable
        ok = bool((a.indicator or "").strip()) and bool((a.target or "").strip())
        checks.append(_check("R3_measurable_indicator", ok,
                             "Indicateur et cible présents" if ok
                             else f"Action « {a.title} » : indicateur mesurable ou cible manquant", a.id))
        # R5 non-stigmatisation
        text = " ".join([a.title, a.description, a.expected_outcome])
        hit = _FORBIDDEN.search(text)
        checks.append(_check("R5_no_diagnosis_no_stigma", hit is None,
                             "Formulation neutre" if hit is None
                             else f"Action « {a.title} » : terme interdit « {hit.group(0)} »", a.id))
        # R6 lien vers des facteurs validés (verrou 2)
        if a.factor_ids:
            bad = [fid for fid in a.factor_ids if fid not in validated]
            checks.append(_check("R6_linked_to_validated_factors", not bad,
                                 "Liée à des facteurs validés" if not bad
                                 else f"Action « {a.title} » : facteurs non validés {bad}", a.id))
        else:
            checks.append(_check("R6_linked_to_validated_factors", False,
                                 f"Action « {a.title} » : aucun facteur validé référencé", a.id))

    hit = _FORBIDDEN.search(" ".join(plan.objectives + [plan.summary]))
    checks.append(_check("R5_no_diagnosis_no_stigma", hit is None,
                         "Objectifs neutres" if hit is None else f"Objectifs : terme interdit « {hit.group(0)} »"))

    # R7 chaque besoin validé et confirmé est couvert par au moins une action
    covered = {fid for a in actions for fid in a.factor_ids}
    for f in validated.values():
        if f.status == "confirmed" and f.id not in covered:
            checks.append(_check("R7_needs_covered", False, f"Facteur confirmé #{f.id} sans action : {f.description}"))

    # R4 ressources : source, disponibilité, fraîcheur, éligibilité
    for m in matches:
        if m.resource_id is None:
            continue
        r = session.get(Resource, m.resource_id)
        if r is None:
            checks.append(_check("R4_resource_valid", False, f"Ressource #{m.resource_id} absente du répertoire", m.action_id))
            continue
        problems = []
        if not r.available:
            problems.append("indisponible")
        if r.last_verified < today - timedelta(days=RESOURCE_MAX_AGE_DAYS):
            problems.append("vérification de plus d'un an")
        if not r.eligibility.strip():
            problems.append("éligibilité non renseignée")
        checks.append(_check("R4_resource_valid", not problems,
                             f"« {r.name} » valide" if not problems else f"« {r.name} » : " + ", ".join(problems),
                             m.action_id))

    verdict = "valid" if all(c["passed"] for c in checks) else "needs_revision"
    return {"verdict": verdict, "checks": checks, "llm_coherence": None, "engine": "rules-v1"}
