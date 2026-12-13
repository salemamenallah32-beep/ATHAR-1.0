"""Les espaces « moi » : ce que chaque rôle voit en arrivant (orientation après connexion)."""
from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select

from .. import audit
from ..db import get_session
from ..enums import CaseStatus, PlanStatus, QuestionnaireStatus, Role
from ..models import Action, Case, Plan, Questionnaire, Student, User
from ..schemas import ConsentUpdate
from ..security import get_current_user, require
from ..utils import v

router = APIRouter(prefix="/me", tags=["me (espaces par rôle)"])
OPEN = [s.value for s in CaseStatus if s not in (CaseStatus.CLOSED, CaseStatus.ROUTINE_MONITORING)]


def _approved_actions(session: Session, owner: str):
    out = []
    for a in session.exec(select(Action).where(Action.owner_name == owner)):
        p = session.get(Plan, a.plan_id)
        if v(p.status) == PlanStatus.APPROVED.value:
            out.append({**a.model_dump(mode="json"), "case_id": p.case_id})
    return out


@router.get("/cases")
def my_cases(user: User = Depends(require(Role.CASE_MANAGER, Role.AUTHORIZED_REVIEWER)),
             session: Session = Depends(get_session)):
    """File du case manager : ses cas ouverts + les cas non attribués, les plus urgents d'abord."""
    order = {"urgent": 0, "high": 1, "medium": 2, "low": 3}
    q = select(Case).where(Case.status.in_(OPEN))
    cases = [c for c in session.exec(q) if c.owner in (None, user.id) or v(user.role) == "authorized_reviewer"]
    cases.sort(key=lambda c: (order.get(v(c.priority), 9), c.created_at))
    return [c.model_dump(mode="json") for c in cases]


@router.get("/actions")
def my_actions(user: User = Depends(require(Role.TEACHER, Role.SUPPORT_STAFF, Role.FOLLOW_UP_STAFF, Role.CASE_MANAGER)),
               session: Session = Depends(get_session)):
    """Actions confiées à l'utilisateur, dans des plans approuvés (verrou 3)."""
    return _approved_actions(session, user.id)


@router.get("/questionnaires")
def my_questionnaires(user: User = Depends(get_current_user), session: Session = Depends(get_session)):
    """Questionnaires à remplir : adressés à l'utilisateur, ou à la famille / l'étudiant de son dossier."""
    pending = [QuestionnaireStatus.SENT.value, QuestionnaireStatus.INCOMPLETE.value]
    rows = session.exec(select(Questionnaire).where(Questionnaire.status.in_(pending))).all()
    role = v(user.role)
    mine = []
    for q in rows:
        if q.recipient_id == user.id:
            mine.append(q)
        elif role in ("family", "student") and v(q.respondent_type) == role:
            case = session.get(Case, q.case_id)
            if case and case.student_id == user.student_id:
                mine.append(q)
    # pas de contexte du cas : le répondant ne voit que les questions
    return [{"id": q.id, "case_id": q.case_id, "language": q.language, "purpose": q.purpose,
             "questions": q.questions, "status": v(q.status)} for q in mine]


@router.get("/classes")
def my_classes(user: User = Depends(require(Role.TEACHER)), session: Session = Depends(get_session)):
    """Accueil enseignant : ses actions et ses questionnaires (les données de classe viennent de l'import)."""
    return {"actions": _approved_actions(session, user.id), "questionnaires": my_questionnaires(user, session)}


@router.get("/student")
def my_student(user: User = Depends(require(Role.FAMILY, Role.STUDENT)), session: Session = Depends(get_session)):
    """Espace famille / étudiant : ce qui est conservé, et le plan approuvé s'il existe."""
    st = session.get(Student, user.student_id)
    if not st:
        raise HTTPException(404, "Aucun étudiant lié à ce compte")
    cases = session.exec(select(Case).where(Case.student_id == st.id)).all()
    plans = []
    for c in cases:
        for p in session.exec(select(Plan).where(Plan.case_id == c.id, Plan.status == PlanStatus.APPROVED)):
            acts = session.exec(select(Action).where(Action.plan_id == p.id)).all()
            plans.append({"case_id": c.id, "objectives": p.objectives, "approved_at": p.approved_at,
                          "actions": [{"title": a.title, "status": v(a.status), "due_date": a.due_date} for a in acts]})
    return {"student": st.model_dump(mode="json"),
            "cases": [{"id": c.id, "status": v(c.status), "opened": c.created_at} for c in cases],
            "approved_plans": plans, "questionnaires_to_answer": my_questionnaires(user, session)}


@router.put("/consents")
def update_consents(body: ConsentUpdate, user: User = Depends(require(Role.FAMILY, Role.STUDENT)),
                    session: Session = Depends(get_session)):
    """Donner ou retirer un consentement. Retirer 'surveys' annule les questionnaires en attente."""
    st = session.get(Student, user.student_id)
    st.consents = {**st.consents, **body.consents}
    session.add(st)
    cancelled = []
    if body.consents.get("surveys") is False or body.consents.get("family_contact") is False:
        for c in session.exec(select(Case).where(Case.student_id == st.id)):
            for q in session.exec(select(Questionnaire).where(Questionnaire.case_id == c.id)):
                stop = body.consents.get("surveys") is False or v(q.respondent_type) == "family"
                if stop and v(q.status) in ("draft", "approved", "sent", "incomplete"):
                    q.status = QuestionnaireStatus.REJECTED
                    session.add(q)
                    cancelled.append(q.id)
    audit.log(session, actor=user.id, actor_type="human", action="consent.update",
              details={"student_id": st.id, "consents": body.consents, "cancelled_questionnaires": cancelled})
    session.commit()
    return {"student_id": st.id, "consents": st.consents, "cancelled_questionnaires": cancelled}
