"""Vues agrégées pour le dashboard (M6). Les tendances respectent k-anonymat (aucun groupe < 5)."""
from collections import Counter
from datetime import date

from fastapi import APIRouter, Depends
from sqlmodel import Session, select

from ..db import get_session
from ..enums import CaseStatus, Role
from ..models import User
from ..security import require
from ..models import Action, Case, Factor, HumanValidation, Plan, Student
from ..utils import v

router = APIRouter(prefix="/dashboard", tags=["dashboard"])
K_MIN = 5
PENDING_LOCK = {
    CaseStatus.SURVEY_PENDING_APPROVAL.value: 1,
    CaseStatus.CAUSE_ANALYSIS_PENDING.value: 2,
    CaseStatus.PLAN_PENDING_APPROVAL.value: 3,
    CaseStatus.FOLLOW_UP_REVIEW.value: 4,
}


@router.get("/summary")
def summary(session: Session = Depends(get_session), user: User = Depends(require(Role.CASE_MANAGER, Role.AUTHORIZED_REVIEWER, Role.LEADERSHIP))):
    cases = session.exec(select(Case)).all()
    return {
        "total_students": len(session.exec(select(Student.id)).all()),
        "total_cases": len(cases),
        "by_status": Counter(v(c.status) for c in cases),
        "by_priority": Counter(v(c.priority) for c in cases),
        "by_support_class": Counter(sc for c in cases for sc in c.support_classes),
        # la direction ne voit pas d'identifiant de cas
        "pending_locks": [] if v(user.role) == "leadership" else
        [{"case_id": c.id, "lock": PENDING_LOCK[v(c.status)], "priority": v(c.priority)}
         for c in cases if v(c.status) in PENDING_LOCK],
    }


@router.get("/alerts")
def alerts(session: Session = Depends(get_session), user: User = Depends(require(Role.CASE_MANAGER, Role.AUTHORIZED_REVIEWER))):
    today = date.today()
    urgent = [c.id for c in session.exec(select(Case)) if v(c.priority) == "urgent" and v(c.status) != "closed"]
    overdue = []
    for p in session.exec(select(Plan).where(Plan.status == "approved")):
        for a in session.exec(select(Action).where(Action.plan_id == p.id)):
            if a.due_date and a.due_date < today and v(a.status) not in ("completed", "cancelled"):
                overdue.append({"case_id": p.case_id, "action_id": a.id, "title": a.title,
                                "owner": a.owner_name, "due_date": a.due_date})
    return {"urgent_cases": urgent, "overdue_actions": overdue}


@router.get("/trends")
def trends(group_by: str = "campus", session: Session = Depends(get_session), user: User = Depends(require(Role.LEADERSHIP, Role.CASE_MANAGER, Role.ADMIN))):
    """Tendances anonymisées par campus ou niveau. Les groupes de moins de 5 étudiants sont masqués."""
    students = {s.id: s for s in session.exec(select(Student))}
    key = (lambda s: s.campus) if group_by == "campus" else (lambda s: s.grade)
    population = Counter(key(s) for s in students.values())
    out = []
    for grp, n in population.items():
        if n < K_MIN:
            out.append({"group": grp, "hidden": True, "reason": f"moins de {K_MIN} étudiants"})
            continue
        cases = [c for c in session.exec(select(Case)) if key(students[c.student_id]) == grp]
        factors = [f for c in cases for f in session.exec(select(Factor).where(Factor.case_id == c.id,
                                                                                Factor.validated == True))]  # noqa: E712
        classes = Counter(sc for c in cases for sc in c.support_classes)
        out.append({"group": grp, "students": n, "cases": len(cases),
                    "by_support_class": {k: c for k, c in classes.items() if c >= 1},
                    "validated_factor_classes": Counter(v(f.support_class) for f in factors)})
    return {"group_by": group_by, "k_min": K_MIN, "groups": out}


@router.get("/impact")
def impact(session: Session = Depends(get_session), user: User = Depends(require(Role.LEADERSHIP, Role.CASE_MANAGER, Role.ADMIN))):
    """Indicateurs d'impact pour le pitch."""
    cases = session.exec(select(Case)).all()
    delays = []
    for c in cases:
        approved = session.exec(select(HumanValidation).where(HumanValidation.case_id == c.id,
                                                              HumanValidation.lock == 3,
                                                              HumanValidation.decision == "approve")).first()
        if approved:
            delays.append((approved.created_at - c.created_at).total_seconds() / 86400)
    actions = [a for p in session.exec(select(Plan).where(Plan.status == "approved"))
               for a in session.exec(select(Action).where(Action.plan_id == p.id))]
    done = sum(1 for a in actions if v(a.status) == "completed")
    closed = [c for c in cases if v(c.status) == "closed"]
    return {
        "avg_days_signal_to_approved_plan": round(sum(delays) / len(delays), 1) if delays else None,
        "actions_total": len(actions), "actions_completed": done,
        "actions_completed_rate": round(done / len(actions), 2) if actions else None,
        "cases_closed": len(closed),
        "human_decisions": len(session.exec(select(HumanValidation)).all()),
    }
