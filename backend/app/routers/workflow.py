"""Réponses aux questionnaires, ressources (Agent 4), validateur de plan, statuts d'actions."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select

from .. import audit
from ..db import get_session
from ..enums import CaseStatus, PlanStatus, QuestionnaireStatus, ResourceType, Role
from ..models import User
from ..security import check_case_access, get_current_user, is_role, require
from ..models import Action, Case, Match, Plan, Questionnaire, Resource, utcnow
from ..schemas import (ActionStatusUpdate, PlanValidationReportIn, QuestionnaireAnswersIn, ResourceMatchesIn)
from ..services.safety import urgent_hits
from ..services.validator import validate_plan
from ..utils import v

router = APIRouter(tags=["workflow"])
MAX_CORRECTION_LOOPS = 2


# ------------------------------------------------------------------ questionnaires

@router.post("/questionnaires/{qid}/answers")
def post_answers(qid: int, body: QuestionnaireAnswersIn, session: Session = Depends(get_session), user: User = Depends(get_current_user)):
    """Les réponses sont des DONNÉES : jamais réinjectées comme instructions dans un prompt."""
    q = session.get(Questionnaire, qid)
    if not q:
        raise HTTPException(404, "Questionnaire introuvable")
    if v(q.status) not in (QuestionnaireStatus.SENT.value, QuestionnaireStatus.INCOMPLETE.value):
        raise HTTPException(409, f"Questionnaire en statut {v(q.status)} : il doit être approuvé (verrou 1) et envoyé")
    case = session.get(Case, q.case_id)
    role = v(user.role)
    allowed = (is_role(user, Role.CASE_MANAGER) or q.recipient_id == user.id
               or (role in ("family", "student") and v(q.respondent_type) == role and user.student_id == case.student_id))
    if not allowed:
        raise HTTPException(403, "Ce questionnaire ne vous est pas adressé")
    valid_ids = {x["id"] for x in q.questions}
    unknown = [a.question_id for a in body.answers if a.question_id not in valid_ids]
    if unknown:
        raise HTTPException(422, f"Questions inconnues : {unknown}")
    answers = [a.model_dump() for a in body.answers]
    answered = {a["question_id"] for a in answers}
    complete = answered >= valid_ids  # "je ne sais pas" / "préfère ne pas répondre" comptent comme réponses
    q.answers, q.respondent_label, q.answered_at = answers, body.respondent_label, utcnow()
    q.status = QuestionnaireStatus.ANSWERED if complete else QuestionnaireStatus.INCOMPLETE
    session.add(q)

    hits = urgent_hits(*[str(a["value"]) for a in answers if a.get("value") is not None])
    if hits:
        case.priority = "urgent"
        audit.log(session, actor="safety_check", actor_type="system", action="case.escalated_urgent",
                  case_id=case.id, details={"matched": hits, "questionnaire_id": qid})
    others = session.exec(select(Questionnaire).where(Questionnaire.case_id == case.id,
                                                      Questionnaire.status == QuestionnaireStatus.SENT)).all()
    if not complete:
        case.status = CaseStatus.INCOMPLETE_RESPONSES
    elif not [o for o in others if o.id != qid]:
        case.status = CaseStatus.RESPONSES_COMPLETE  # Agent 2 peut tourner
    case.updated_at = utcnow()
    session.add(case)
    audit.log(session, actor=user.id, actor_type="human", action="questionnaire.answers",
              case_id=case.id, details={"questionnaire_id": qid, "complete": complete})
    session.commit()
    return {"questionnaire_id": qid, "status": v(q.status), "complete": complete,
            "missing": sorted(valid_ids - answered), "urgent": bool(hits),
            "ready_for_agent2": complete and not [o for o in others if o.id != qid]}


# ------------------------------------------------------------------ ressources (répertoire validé)

@router.get("/resources", response_model=list[Resource])
def list_resources(type: ResourceType | None = None, support_class: str | None = None, city: str | None = None,
                   available_only: bool = True, session: Session = Depends(get_session), user: User = Depends(get_current_user)):
    q = select(Resource)
    if type:
        q = q.where(Resource.type == type)
    if city:
        q = q.where(Resource.city == city)
    if available_only:
        q = q.where(Resource.available == True)  # noqa: E712
    res = session.exec(q.order_by(Resource.id)).all()
    if support_class:
        res = [r for r in res if support_class in r.support_classes]
    return res


@router.get("/resources/{rid}", response_model=Resource)
def get_resource(rid: int, session: Session = Depends(get_session), user: User = Depends(get_current_user)):
    r = session.get(Resource, rid)
    if not r:
        raise HTTPException(404, "Ressource introuvable")
    return r


@router.post("/plans/{plan_id}/matches", status_code=201)
def post_matches(plan_id: int, body: ResourceMatchesIn, session: Session = Depends(get_session), user: User = Depends(require(Role.AGENT))):
    """Agent 4. Remplace les correspondances précédentes de ce plan."""
    plan = _plan_or_404(session, plan_id)
    action_ids = {a.id for a in session.exec(select(Action).where(Action.plan_id == plan_id))}
    for m in body.matches:
        if m.action_id not in action_ids:
            raise HTTPException(422, f"action_id {m.action_id} n'appartient pas au plan {plan_id}")
        if not session.get(Resource, m.resource_id):
            raise HTTPException(422, f"resource_id {m.resource_id} absent du répertoire validé (aucune ressource inventée)")
    for old in session.exec(select(Match).where(Match.plan_id == plan_id)):
        session.delete(old)
    for m in body.matches:
        session.add(Match(plan_id=plan_id, model_version=body.model_version, **m.model_dump()))
    for u in body.unmet_needs:
        session.add(Match(plan_id=plan_id, action_id=u.action_id, unmet_need=u.need, justification=u.reason,
                          model_version=body.model_version))
    audit.log(session, actor="agent4", actor_type="agent", action="agent4.matches", case_id=plan.case_id,
              model_version=body.model_version,
              details={"plan_id": plan_id, "matches": len(body.matches), "unmet": len(body.unmet_needs)})
    session.commit()
    return {"plan_id": plan_id, "matches": len(body.matches), "unmet_needs": len(body.unmet_needs)}


@router.get("/unmet-needs")
def unmet_needs(session: Session = Depends(get_session), user: User = Depends(require(Role.CASE_MANAGER, Role.ADMIN, Role.LEADERSHIP))):
    """Besoins sans service validé : montre aux partenaires (PNUD) où les services manquent."""
    rows = session.exec(select(Match).where(Match.unmet_need != None)).all()  # noqa: E711
    return [{"plan_id": m.plan_id, "action_id": m.action_id, "need": m.unmet_need, "reason": m.justification,
             "created_at": m.created_at} for m in rows]


# ------------------------------------------------------------------ validateur (phase 7)

def _plan_or_404(session: Session, plan_id: int) -> Plan:
    p = session.get(Plan, plan_id)
    if not p:
        raise HTTPException(404, "Plan introuvable")
    return p


def _store_report(session: Session, plan: Plan, report: dict, actor: str) -> dict:
    case = session.get(Case, plan.case_id)
    if report["verdict"] == "valid":
        plan.status = PlanStatus.VALIDATED
        case.status = CaseStatus.PLAN_PENDING_APPROVAL
        nxt = "verrou 3 : approbation humaine"
    elif plan.correction_loops >= MAX_CORRECTION_LOOPS:
        plan.status = PlanStatus.NEEDS_REVISION
        case.status = CaseStatus.PLAN_PENDING_APPROVAL
        nxt = f"{MAX_CORRECTION_LOOPS} boucles atteintes : un humain reprend la main (verrou 3)"
    else:
        plan.status = PlanStatus.NEEDS_REVISION
        nxt = "retour Agent 3 : refaire seulement les points en échec"
    report = {**report, "next": nxt, "checked_at": utcnow().isoformat()}
    plan.validation_report = report
    case.updated_at = utcnow()
    session.add(plan)
    session.add(case)
    audit.log(session, actor=actor, actor_type="agent", action="validator.report", case_id=plan.case_id,
              details={"plan_id": plan.id, "verdict": report["verdict"],
                       "failed": [c["rule_id"] for c in report["checks"] if not c["passed"]]})
    session.commit()
    return {"plan_id": plan.id, "plan_status": v(plan.status), "case_status": v(case.status), **report}


@router.post("/plans/{plan_id}/validate")
def run_validator(plan_id: int, session: Session = Depends(get_session), user: User = Depends(require(Role.AGENT, Role.CASE_MANAGER))):
    """Lance les règles déterministes du validateur (rules first)."""
    plan = _plan_or_404(session, plan_id)
    return _store_report(session, plan, validate_plan(session, plan), actor="validator-rules")


@router.post("/plans/{plan_id}/validation-report")
def post_validation_report(plan_id: int, body: PlanValidationReportIn, session: Session = Depends(get_session), user: User = Depends(require(Role.AGENT))):
    """Si le validateur (ou la vérif LLM optionnelle) tourne hors backend."""
    plan = _plan_or_404(session, plan_id)
    return _store_report(session, plan, body.model_dump(mode="json"), actor="validator-external")


@router.get("/plans/{plan_id}")
def get_plan(plan_id: int, session: Session = Depends(get_session), user: User = Depends(require(Role.CASE_MANAGER, Role.AUTHORIZED_REVIEWER, Role.AGENT))):
    from .cases import plan_bundle
    plan = _plan_or_404(session, plan_id)
    check_case_access(user, session.get(Case, plan.case_id))
    return plan_bundle(session, plan)


# ------------------------------------------------------------------ actions (suivi)

@router.patch("/actions/{action_id}", response_model=Action)
def update_action(action_id: int, body: ActionStatusUpdate, session: Session = Depends(get_session), user: User = Depends(get_current_user)):
    a = session.get(Action, action_id)
    if not a:
        raise HTTPException(404, "Action introuvable")
    plan = session.get(Plan, a.plan_id)
    if a.owner_name != user.id:
        if not is_role(user, Role.CASE_MANAGER):
            raise HTTPException(403, "Seul le responsable de l'action ou le case manager peut la mettre à jour")
        check_case_access(user, session.get(Case, plan.case_id))
    if v(plan.status) != PlanStatus.APPROVED.value:
        raise HTTPException(409, "Une action ne démarre qu'après l'approbation du plan (verrou 3)")
    a.status, a.updated_at = body.status, utcnow()
    session.add(a)
    audit.log(session, actor=user.id, actor_type="human", action="action.status", case_id=plan.case_id,
              details={"action_id": action_id, "status": body.status, "note": body.note})
    session.commit()
    session.refresh(a)
    return a
