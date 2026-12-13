"""Phase 1 : étudiants pseudonymisés et données brutes (entrée A : import CSV)."""
import csv
import io
from datetime import date

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from pydantic import ValidationError
from sqlmodel import Session, select

from .. import audit
from ..db import get_session
from ..enums import Role
from ..models import Event, Student, StudentIdentity, User
from ..security import get_current_user, require
from ..schemas import EventCreate, StudentCreate
from ..utils import next_student_id

router = APIRouter(tags=["students & intake"])


@router.get("/students", response_model=list[Student])
def list_students(campus: str | None = None, grade: str | None = None, session: Session = Depends(get_session), user: User = Depends(require(Role.CASE_MANAGER, Role.AUTHORIZED_REVIEWER, Role.AGENT))):
    q = select(Student)
    if campus:
        q = q.where(Student.campus == campus)
    if grade:
        q = q.where(Student.grade == grade)
    return session.exec(q.order_by(Student.id)).all()


@router.post("/students", response_model=Student, status_code=201)
def create_student(body: StudentCreate, session: Session = Depends(get_session), user: User = Depends(require(Role.ADMIN, Role.CASE_MANAGER))):
    sid = next_student_id(session)
    s = Student(id=sid, grade=body.grade, campus=body.campus, language=body.language, consents=body.consents)
    session.add(s)
    session.add(StudentIdentity(student_id=sid, first_name=body.first_name, last_name=body.last_name))
    audit.log(session, actor=user.id, actor_type="human", action="student.create", details={"student_id": sid})
    session.commit()
    session.refresh(s)
    return s


@router.get("/students/{student_id}", response_model=Student)
def get_student(student_id: str, session: Session = Depends(get_session), user: User = Depends(require(Role.CASE_MANAGER, Role.AUTHORIZED_REVIEWER, Role.AGENT))):
    s = session.get(Student, student_id)
    if not s:
        raise HTTPException(404, "Étudiant introuvable")
    return s


@router.get("/students/{student_id}/identity")
def get_identity(student_id: str, session: Session = Depends(get_session),
                 user: User = Depends(require(Role.CASE_MANAGER, Role.ADMIN))):
    """Ré-attache le nom, pour l'interface humaine uniquement. Jamais pour un agent. Chaque lecture est tracée."""
    ident = session.get(StudentIdentity, student_id)
    if not ident:
        raise HTTPException(404, "Identité introuvable")
    audit.log(session, actor=user.id, actor_type="human", action="identity.view", details={"student_id": student_id})
    session.commit()
    return {"student_id": student_id, "first_name": ident.first_name, "last_name": ident.last_name}


@router.get("/students/{student_id}/events", response_model=list[Event])
def list_events(student_id: str, type: str | None = None, since: date | None = None,
                session: Session = Depends(get_session), user: User = Depends(require(Role.CASE_MANAGER, Role.AUTHORIZED_REVIEWER, Role.AGENT))):
    q = select(Event).where(Event.student_id == student_id)
    if type:
        q = q.where(Event.type == type)
    if since:
        q = q.where(Event.date >= since)
    return session.exec(q.order_by(Event.date)).all()


@router.post("/events", response_model=Event, status_code=201)
def create_event(body: EventCreate, session: Session = Depends(get_session), user: User = Depends(require(Role.CASE_MANAGER, Role.TEACHER, Role.SUPPORT_STAFF, Role.AGENT, Role.ADMIN))):
    if not session.get(Student, body.student_id):
        raise HTTPException(422, f"Étudiant {body.student_id} inconnu")
    e = Event(**body.model_dump())
    session.add(e)
    audit.log(session, actor=body.source, actor_type="system", action="event.create",
              details={"student_id": body.student_id, "type": body.type})
    session.commit()
    session.refresh(e)
    return e


@router.post("/intake/csv")
async def import_csv(file: UploadFile = File(...), session: Session = Depends(get_session), user: User = Depends(require(Role.ADMIN, Role.CASE_MANAGER))):
    """Entrée A. Colonnes : student_id,date,type,value,subject,text,source.
    Les lignes invalides sont rejetées et listées ; rien d'invalide n'entre dans le pipeline."""
    raw = (await file.read()).decode("utf-8-sig")
    known = set(session.exec(select(Student.id)).all())
    accepted, rejected = 0, []
    for i, row in enumerate(csv.DictReader(io.StringIO(raw)), start=2):
        row = {k: (v.strip() or None) if isinstance(v, str) else v for k, v in row.items() if k}
        try:
            ev = EventCreate(**row)
        except ValidationError as exc:
            rejected.append({"line": i, "errors": [e["msg"] + " @ " + ".".join(map(str, e["loc"])) for e in exc.errors()]})
            continue
        if ev.student_id not in known:
            rejected.append({"line": i, "errors": [f"student_id {ev.student_id} inconnu"]})
            continue
        session.add(Event(**ev.model_dump()))
        accepted += 1
    audit.log(session, actor=user.id, actor_type="human", action="intake.csv",
              details={"file": file.filename, "accepted": accepted, "rejected": len(rejected)})
    session.commit()
    return {"accepted": accepted, "rejected": rejected}
