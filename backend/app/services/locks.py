"""Les 4 verrous humains : chaque décision est tracée et fait avancer l'état du cas."""
from __future__ import annotations

from fastapi import HTTPException
from sqlmodel import Session, select

from .. import audit
from ..enums import (ActionStatus, CaseStatus, LockDecision, PlanStatus, QuestionnaireStatus, Role)
from ..utils import v
from ..models import Action, Case, Factor, HumanValidation, Plan, ProgressReport, Questionnaire, utcnow
from ..schemas import LockDecisionIn

ALLOWED_ROLES = {Role.CASE_MANAGER.value, Role.AUTHORIZED_REVIEWER.value}
ALLOWED_DECISIONS = {
    1: {"approve", "modify", "reject"},
    2: {"approve", "modify", "more_info", "reject"},
    3: {"approve", "modify", "reject"},
    4: {"maintain", "adapt", "close"},
}
EXPECTED_STATUS = {
    1: {CaseStatus.SURVEY_PENDING_APPROVAL, CaseStatus.NEEDS_INVESTIGATION, CaseStatus.NEW,
        CaseStatus.SURVEYS_SENT, CaseStatus.INCOMPLETE_RESPONSES, CaseStatus.RESPONSES_COMPLETE},
    2: {CaseStatus.CAUSE_ANALYSIS_PENDING},
    3: {CaseStatus.PLAN_PENDING_APPROVAL, CaseStatus.PLANNING},
    4: {CaseStatus.FOLLOW_UP_REVIEW, CaseStatus.ACTIVE},
}
NEEDS_REASON = {"reject", "modify", "close", "more_info", "adapt"}


def _bad(msg: str, code: int = 409):
    raise HTTPException(status_code=code, detail=msg)


def apply_lock(session: Session, case: Case, lock: int, body: LockDecisionIn, user=None) -> tuple[HumanValidation, str]:
    from ..security import auth_disabled
    decision = v(body.decision)
    if user is not None and not auth_disabled():
        reviewer_id, role = user.id, v(user.role)      # le relecteur vient du jeton, jamais du corps
    else:
        reviewer_id, role = body.reviewer_id or "dev", v(body.reviewer_role) or Role.CASE_MANAGER.value
    if role not in ALLOWED_ROLES:
        _bad(f"Le rôle {role} ne peut pas valider un verrou", 403)
    if decision not in ALLOWED_DECISIONS[lock]:
        _bad(f"Décision {decision} invalide pour le verrou {lock} (attendu : {sorted(ALLOWED_DECISIONS[lock])})", 422)
    if decision in NEEDS_REASON and not body.reason.strip():
        _bad(f"Une raison est obligatoire pour '{decision}'", 422)
    if v(case.status) not in {s.value for s in EXPECTED_STATUS[lock]}:
        _bad(f"Le cas est en statut {case.status}, verrou {lock} impossible maintenant")

    target_type, target_id, msg = "case", body.target_id, ""

    if lock == 1:
        target_type = "questionnaire"
        q = session.get(Questionnaire, body.target_id) if body.target_id else None
        if not q or q.case_id != case.id:
            _bad("target_id doit être un questionnaire de ce cas", 422)
        if v(q.status) != QuestionnaireStatus.DRAFT.value:
            _bad(f"Questionnaire déjà en statut {q.status}")
        if decision == "reject":
            q.status = QuestionnaireStatus.REJECTED
            msg = "Questionnaire rejeté, Agent 1 peut en régénérer un"
            if body.edits and body.edits.get("dismiss_case"):
                # fausse alerte : clôture directe avec raison tracée
                case.status, case.closed_at, case.closure_reason = CaseStatus.CLOSED, utcnow(), body.reason
                msg = "Fausse alerte : cas clôturé"
        else:
            if decision == "modify":
                if not body.edits or "questions" not in body.edits:
                    _bad("edits.questions est requis pour 'modify'", 422)
                q.questions = body.edits["questions"]
            if body.edits and body.edits.get("recipient_id"):
                q.recipient_id = body.edits["recipient_id"]
            q.status, q.sent_at = QuestionnaireStatus.SENT, utcnow()
            session.add(q)
            drafts_left = session.exec(select(Questionnaire).where(
                Questionnaire.case_id == case.id, Questionnaire.status == QuestionnaireStatus.DRAFT,
                Questionnaire.id != q.id)).first()
            case.status = CaseStatus.SURVEY_PENDING_APPROVAL if drafts_left else CaseStatus.SURVEYS_SENT
            case.survey_rounds += 1
            msg = "Questionnaire approuvé et envoyé"
        session.add(q)

    elif lock == 2:
        factors = session.exec(select(Factor).where(Factor.case_id == case.id, Factor.active == True)).all()  # noqa: E712
        if decision in {"approve", "modify"}:
            overrides = (body.edits or {}).get("factor_status", {})
            for f in factors:
                if str(f.id) in overrides:
                    f.status = overrides[str(f.id)]
                f.validated = v(f.status) in ("confirmed", "hypothesis")
                session.add(f)
            case.status = CaseStatus.PLANNING
            msg = "Analyse des causes validée, Agent 3 peut planifier"
        elif decision == "more_info":
            case.status = CaseStatus.NEEDS_INVESTIGATION
            msg = "Plus d'investigation demandée : retour Agent 1"
        else:
            for f in factors:
                f.active = False
                session.add(f)
            case.status = CaseStatus.RESPONSES_COMPLETE
            msg = "Analyse rejetée : Agent 2 doit refaire l'analyse"

    elif lock == 3:
        target_type = "plan"
        plan = session.get(Plan, body.target_id) if body.target_id else None
        if not plan or plan.case_id != case.id:
            _bad("target_id doit être un plan de ce cas", 422)
        if decision == "approve":
            plan.status, plan.approved_at = PlanStatus.APPROVED, utcnow()
            case.status = CaseStatus.ACTIVE
            for a in session.exec(select(Action).where(Action.plan_id == plan.id)).all():
                a.status = ActionStatus.NOT_STARTED
                session.add(a)
            msg = "Plan approuvé : interventions activées"
        elif decision == "modify":
            plan.status = PlanStatus.NEEDS_REVISION
            case.status = CaseStatus.PLANNING
            msg = "Modification demandée : nouvelle version à valider"
        else:
            plan.status = PlanStatus.REJECTED
            case.status = CaseStatus.PLANNING
            msg = "Plan rejeté : retour Agent 3 avec instructions"
        session.add(plan)

    elif lock == 4:
        target_type = "progress_report"
        if body.target_id:
            pr = session.get(ProgressReport, body.target_id)
            if not pr or pr.case_id != case.id:
                _bad("target_id doit être un rapport de suivi de ce cas", 422)
        if decision == "close":
            case.status, case.closed_at, case.closure_reason = CaseStatus.CLOSED, utcnow(), body.reason
            msg = "Cas clôturé par un humain"
        elif decision == "adapt":
            case.status = CaseStatus.PLANNING
            msg = "Plan à adapter : retour Agent 3"
        else:
            case.status = CaseStatus.ACTIVE
            msg = "Accompagnement maintenu"

    case.updated_at = utcnow()
    session.add(case)
    hv = HumanValidation(case_id=case.id, lock=lock, decision=decision, reviewer_id=reviewer_id,
                         reviewer_role=role, target_type=target_type, target_id=target_id,
                         reason=body.reason, edits=body.edits or {})
    session.add(hv)
    audit.log(session, actor=reviewer_id, actor_type="human", action=f"lock{lock}.{decision}",
              case_id=case.id, details={"target_type": target_type, "target_id": target_id,
                                        "reason": body.reason, "new_status": v(case.status)})
    return hv, msg
