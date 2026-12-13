"""Phase 2 (M1) : API des cas + points d'entrée des sorties d'agents + verrous humains."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlmodel import Session, select

from .. import audit
from ..db import get_session
from ..enums import CaseStatus, LockNumber, PlanStatus, Priority, QuestionnaireStatus, Role
from ..security import check_case_access, get_current_user, require, is_role
from ..models import User
from ..models import (Action, AuditLog, Case, CauseAnalysis, Event, Factor, HumanValidation, Match, Plan,
                      ProgressReport, Questionnaire, Signal, Student, utcnow)
from ..schemas import (AgentContext, CaseCreate, CaseUpdate, CauseAnalysisIn, LockDecisionIn, LockResult,
                       PlanDraftIn, ProgressReportIn, QuestionnaireDraftIn, SituationReportIn)
from ..services.locks import apply_lock
from ..services.safety import urgent_hits
from ..utils import next_case_id, v

router = APIRouter(tags=["cases"])
OPEN_STATUSES = [s.value for s in CaseStatus if s not in (CaseStatus.CLOSED, CaseStatus.ROUTINE_MONITORING)]


# ------------------------------------------------------------------ helpers

def get_case_or_404(session: Session, case_id: str, user: User | None = None) -> Case:
    c = session.get(Case, case_id)
    if not c:
        raise HTTPException(404, f"Cas {case_id} introuvable")
    if user is not None:
        check_case_access(user, c)
    return c


def _dump(obj) -> dict:
    return obj.model_dump(mode="json")


def current_plan(session: Session, case_id: str) -> Plan | None:
    return session.exec(select(Plan).where(Plan.case_id == case_id).order_by(Plan.version.desc())).first()


def plan_bundle(session: Session, plan: Plan | None) -> dict | None:
    if not plan:
        return None
    actions = session.exec(select(Action).where(Action.plan_id == plan.id)).all()
    matches = session.exec(select(Match).where(Match.plan_id == plan.id)).all()
    return {**_dump(plan), "actions": [_dump(a) for a in actions], "matches": [_dump(m) for m in matches]}


def case_detail(session: Session, case: Case) -> dict:
    cid = case.id
    student = session.get(Student, case.student_id)
    analysis = session.exec(select(CauseAnalysis).where(CauseAnalysis.case_id == cid)
                            .order_by(CauseAnalysis.id.desc())).first()
    return {
        **_dump(case),
        "student": _dump(student) if student else None,
        "signals": [_dump(x) for x in session.exec(select(Signal).where(Signal.case_id == cid))],
        "questionnaires": [_dump(x) for x in session.exec(select(Questionnaire).where(Questionnaire.case_id == cid))],
        "factors": [_dump(x) for x in session.exec(select(Factor).where(Factor.case_id == cid, Factor.active == True))],  # noqa: E712
        "cause_analysis": _dump(analysis) if analysis else None,
        "plan": plan_bundle(session, current_plan(session, cid)),
        "plan_versions": [{"id": p.id, "version": p.version, "status": v(p.status)}
                          for p in session.exec(select(Plan).where(Plan.case_id == cid).order_by(Plan.version))],
        "progress_reports": [_dump(x) for x in session.exec(select(ProgressReport).where(ProgressReport.case_id == cid))],
        "validations": [_dump(x) for x in session.exec(select(HumanValidation).where(HumanValidation.case_id == cid)
                                                         .order_by(HumanValidation.id))],
    }


def _touch(session: Session, case: Case, status: CaseStatus | None = None):
    if status:
        case.status = status
    case.updated_at = utcnow()
    session.add(case)


def _escalate_if_urgent(session: Session, case: Case, *texts: str | None):
    hits = urgent_hits(*texts)
    if hits:
        case.priority = Priority.URGENT
        audit.log(session, actor="safety_check", actor_type="system", action="case.escalated_urgent",
                  case_id=case.id, details={"matched": hits, "note": "Alerter la personne référente immédiatement"})
    return hits


# ------------------------------------------------------------------ CRUD cas

@router.get("/cases")
def list_cases(status: CaseStatus | None = None, priority: Priority | None = None,
               support_class: str | None = None, owner: str | None = None,
               open_only: bool = False, session: Session = Depends(get_session), user: User = Depends(require(Role.CASE_MANAGER, Role.AUTHORIZED_REVIEWER, Role.AGENT))):
    q = select(Case)
    if status:
        q = q.where(Case.status == status)
    if priority:
        q = q.where(Case.priority == priority)
    if owner:
        q = q.where(Case.owner == owner)
    if open_only:
        q = q.where(Case.status.in_(OPEN_STATUSES))
    cases = session.exec(q.order_by(Case.id)).all()
    if v(user.role) == Role.CASE_MANAGER.value:
        cases = [c for c in cases if c.owner in (None, user.id)]  # moindre privilège
    if support_class:
        cases = [c for c in cases if support_class in c.support_classes]
    return [_dump(c) for c in cases]


@router.post("/cases", status_code=201)
def create_case(body: CaseCreate, session: Session = Depends(get_session), user: User = Depends(require(Role.CASE_MANAGER, Role.TEACHER, Role.SUPPORT_STAFF, Role.AGENT))):
    """Entrée B (manuelle) ou ouverture par Agent 1. Si un cas est déjà ouvert pour
    cet étudiant, l'observation y est ajoutée au lieu de créer un doublon."""
    if not session.get(Student, body.student_id):
        raise HTTPException(422, f"Étudiant {body.student_id} inconnu")
    existing = session.exec(select(Case).where(Case.student_id == body.student_id,
                                               Case.status.in_(OPEN_STATUSES))).first()
    session.add(Event(student_id=body.student_id, date=utcnow().date(), type="staff_report",
                      text=body.reason, source=body.source))
    if existing:
        hits = _escalate_if_urgent(session, existing, body.reason)
        _touch(session, existing)
        audit.log(session, actor=user.id, actor_type="human", action="case.append_observation", case_id=existing.id,
                  details={"source": body.source})
        session.commit()
        return {"case_id": existing.id, "appended": True, "urgent": bool(hits)}
    owner = body.owner or (user.id if v(user.role) == Role.CASE_MANAGER.value else None)
    case = Case(id=next_case_id(session), student_id=body.student_id, opening_reason=body.reason,
                opening_source=body.source, owner=owner)
    session.add(case)
    hits = _escalate_if_urgent(session, case, body.reason)
    audit.log(session, actor=user.id, actor_type="agent" if v(user.role) == "agent" else "human",
              action="case.create", case_id=case.id, details={"source": body.source})
    session.commit()
    return {"case_id": case.id, "appended": False, "urgent": bool(hits)}


@router.get("/cases/{case_id}")
def get_case(case_id: str, session: Session = Depends(get_session), user: User = Depends(require(Role.CASE_MANAGER, Role.AUTHORIZED_REVIEWER, Role.AGENT))):
    """Vue complète pour le dashboard (M6)."""
    return case_detail(session, get_case_or_404(session, case_id, user))


@router.patch("/cases/{case_id}")
def update_case(case_id: str, body: CaseUpdate, session: Session = Depends(get_session), user: User = Depends(require(Role.CASE_MANAGER, Role.AUTHORIZED_REVIEWER))):
    case = get_case_or_404(session, case_id, user)
    changes = body.model_dump(exclude_none=True, exclude={"actor"})
    if changes.get("status") == CaseStatus.CLOSED.value:
        raise HTTPException(409, "La clôture passe par le verrou 4 (ou le rejet au verrou 1)")
    for k, val in changes.items():
        setattr(case, k, val)
    _touch(session, case)
    audit.log(session, actor=user.id, actor_type="human", action="case.update", case_id=case_id, details=changes)
    session.commit()
    return _dump(case)


@router.get("/cases/{case_id}/agent-context", response_model=AgentContext)
def agent_context(case_id: str, session: Session = Depends(get_session), user: User = Depends(require(Role.AGENT))):
    """Pour l'orchestrateur (M5) : tout le cas, pseudonymisé, sans aucun nom."""
    case = get_case_or_404(session, case_id, user)
    st = session.get(Student, case.student_id)
    d = case_detail(session, case)
    events = session.exec(select(Event).where(Event.student_id == case.student_id).order_by(Event.date)).all()
    return AgentContext(
        case_id=case.id, student_id=st.id, grade=st.grade, campus=st.campus, language=st.language,
        consents=st.consents, status=v(case.status), events=[_dump(e) for e in events],
        signals=d["signals"], classification=case.classification, questionnaires=d["questionnaires"],
        factors=d["factors"], current_plan=d["plan"], progress_reports=d["progress_reports"])


@router.get("/cases/{case_id}/audit", response_model=list[AuditLog])
def case_audit(case_id: str, session: Session = Depends(get_session), user: User = Depends(require(Role.CASE_MANAGER, Role.AUTHORIZED_REVIEWER))):
    get_case_or_404(session, case_id, user)
    return session.exec(select(AuditLog).where(AuditLog.case_id == case_id).order_by(AuditLog.id)).all()


# ------------------------------------------------------------------ Agent 1 (M2)

@router.post("/cases/{case_id}/situation-report")
def post_situation_report(case_id: str, body: SituationReportIn, session: Session = Depends(get_session), user: User = Depends(require(Role.AGENT))):
    case = get_case_or_404(session, case_id, user)
    for s in body.signals:
        session.add(Signal(case_id=case_id, model_version=body.model_version, **s.model_dump()))
    # Accessibilité : seulement si une source autorisée le confirme -> jamais déduite seule par l'agent
    classes = [c.model_dump() for c in body.classes]
    case.classification = classes
    case.support_classes = [c["support_class"] for c in classes if c["support_class"] != "accessibility"
                            or any(s.support_class == "accessibility" and any(src.kind == "record" for src in s.sources)
                                   for s in body.signals)]
    case.missing_information = body.missing_information
    case.needs_investigation = body.needs_investigation
    case.summary = body.summary
    if case.priority != Priority.URGENT:
        case.priority = body.proposed_priority
    if body.no_signal:
        new = CaseStatus.ROUTINE_MONITORING
    elif body.needs_investigation:
        new = CaseStatus.NEEDS_INVESTIGATION
    else:
        new = CaseStatus.CAUSE_ANALYSIS_PENDING  # assez d'info : Agent 2 directement
    _touch(session, case, new)
    audit.log(session, actor="agent1", actor_type="agent", action="agent1.situation_report", case_id=case_id,
              model_version=body.model_version, details={"signals": len(body.signals), "new_status": new.value})
    session.commit()
    return {"case_id": case_id, "status": new.value, "support_classes": case.support_classes}


@router.post("/cases/{case_id}/questionnaires", status_code=201)
def post_questionnaire(case_id: str, body: QuestionnaireDraftIn, session: Session = Depends(get_session), user: User = Depends(require(Role.AGENT))):
    case = get_case_or_404(session, case_id, user)
    st = session.get(Student, case.student_id)
    if not st.consents.get("surveys", False):
        raise HTTPException(409, "Pas de consentement 'surveys' pour cet étudiant : aucun questionnaire")
    if body.respondent_type == "family" and not st.consents.get("family_contact", False):
        raise HTTPException(409, "Pas de consentement 'family_contact' : pas de questionnaire famille")
    q = Questionnaire(case_id=case_id, respondent_type=body.respondent_type, language=body.language,
                      purpose=body.purpose, questions=[x.model_dump() for x in body.questions],
                      model_version=body.model_version)
    session.add(q)
    _touch(session, case, CaseStatus.SURVEY_PENDING_APPROVAL)
    audit.log(session, actor="agent1", actor_type="agent", action="agent1.questionnaire_draft",
              case_id=case_id, model_version=body.model_version, details={"respondent": body.respondent_type})
    session.commit()
    session.refresh(q)
    return _dump(q)


@router.get("/cases/{case_id}/questionnaires", response_model=list[Questionnaire])
def list_questionnaires(case_id: str, session: Session = Depends(get_session), user: User = Depends(require(Role.CASE_MANAGER, Role.AUTHORIZED_REVIEWER, Role.AGENT))):
    get_case_or_404(session, case_id, user)
    return session.exec(select(Questionnaire).where(Questionnaire.case_id == case_id)).all()


# ------------------------------------------------------------------ Agent 2 (M3)

@router.post("/cases/{case_id}/cause-analysis", status_code=201)
def post_cause_analysis(case_id: str, body: CauseAnalysisIn, session: Session = Depends(get_session), user: User = Depends(require(Role.AGENT))):
    case = get_case_or_404(session, case_id, user)
    for old in session.exec(select(Factor).where(Factor.case_id == case_id, Factor.active == True)):  # noqa: E712
        old.active = False
        session.add(old)
    ids = []
    for f in body.factors:
        row = Factor(case_id=case_id, model_version=body.model_version, **f.model_dump())
        session.add(row)
        session.flush()
        ids.append(row.id)
    session.add(CauseAnalysis(case_id=case_id, model_version=body.model_version,
                              **body.model_dump(exclude={"factors", "model_version"})))
    new = CaseStatus.CAUSE_ANALYSIS_PENDING
    _touch(session, case, new)
    audit.log(session, actor="agent2", actor_type="agent", action="agent2.cause_analysis", case_id=case_id,
              model_version=body.model_version, details={"factor_ids": ids, "sufficient": body.information_sufficient})
    session.commit()
    return {"case_id": case_id, "factor_ids": ids, "status": new.value,
            "next": "verrou 2" if body.information_sufficient else "verrou 2 (l'humain peut demander more_info)"}


# ------------------------------------------------------------------ Agent 3 (M4)

@router.post("/cases/{case_id}/plans", status_code=201)
def post_plan(case_id: str, body: PlanDraftIn, session: Session = Depends(get_session), user: User = Depends(require(Role.AGENT))):
    case = get_case_or_404(session, case_id, user)
    prev = current_plan(session, case_id)
    loops = 0
    if prev:
        if v(prev.status) == PlanStatus.NEEDS_REVISION.value:
            loops = prev.correction_loops + 1
        if v(prev.status) not in (PlanStatus.APPROVED.value, PlanStatus.REJECTED.value):
            prev.status = PlanStatus.SUPERSEDED
            session.add(prev)
    plan = Plan(case_id=case_id, version=(prev.version + 1) if prev else 1, objectives=body.objectives,
                summary=body.summary, model_version=body.model_version, correction_loops=loops)
    session.add(plan)
    session.flush()
    action_ids = []
    for a in body.actions:
        row = Action(plan_id=plan.id, **a.model_dump())
        session.add(row)
        session.flush()
        action_ids.append(row.id)
    _touch(session, case, CaseStatus.PLANNING)
    audit.log(session, actor="agent3", actor_type="agent", action="agent3.plan_draft", case_id=case_id,
              model_version=body.model_version, details={"plan_id": plan.id, "version": plan.version})
    session.commit()
    return {"plan_id": plan.id, "version": plan.version, "action_ids": action_ids, "correction_loops": loops}


# ------------------------------------------------------------------ Agent 6 (M5)

@router.post("/cases/{case_id}/progress-reports", status_code=201)
def post_progress(case_id: str, body: ProgressReportIn, session: Session = Depends(get_session), user: User = Depends(require(Role.AGENT))):
    case = get_case_or_404(session, case_id, user)
    plan = session.get(Plan, body.plan_id)
    if not plan or plan.case_id != case_id:
        raise HTTPException(422, "plan_id n'appartient pas à ce cas")
    pr = ProgressReport(case_id=case_id, **body.model_dump())
    session.add(pr)
    _touch(session, case, CaseStatus.FOLLOW_UP_REVIEW)
    audit.log(session, actor="agent6", actor_type="agent", action="agent6.progress_report", case_id=case_id,
              model_version=body.model_version, details={"evolution": body.evolution, "proposal": body.proposal})
    session.commit()
    session.refresh(pr)
    return _dump(pr)


# ------------------------------------------------------------------ verrous humains

@router.post("/cases/{case_id}/locks/{lock}", response_model=LockResult)
def post_lock(case_id: str, lock: LockNumber, body: LockDecisionIn, session: Session = Depends(get_session), user: User = Depends(require(Role.CASE_MANAGER, Role.AUTHORIZED_REVIEWER))):
    case = get_case_or_404(session, case_id, user)
    hv, msg = apply_lock(session, case, int(lock), body, user)
    session.commit()
    session.refresh(hv)
    return LockResult(validation_id=hv.id, case_id=case_id, lock=lock, decision=v(hv.decision),
                      new_status=v(case.status), message=msg)


@router.get("/cases/{case_id}/validations", response_model=list[HumanValidation])
def list_validations(case_id: str, session: Session = Depends(get_session), user: User = Depends(require(Role.CASE_MANAGER, Role.AUTHORIZED_REVIEWER))):
    get_case_or_404(session, case_id, user)
    return session.exec(select(HumanValidation).where(HumanValidation.case_id == case_id)
                        .order_by(HumanValidation.id)).all()
