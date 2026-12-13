"""Console admin : comptes, rôles, répertoire de ressources. Aucun contenu de dossier étudiant."""
from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select

from .. import audit
from ..db import get_session
from ..enums import Role
from ..models import Resource, Student, User
from ..schemas import ResourceCreate, ResourceUpdate, UserCreate, UserOut, UserUpdate
from ..security import hash_password, require
from ..utils import v

router = APIRouter(prefix="/admin", tags=["admin"])
ADMIN = require(Role.ADMIN)


@router.get("/users", response_model=list[UserOut])
def list_users(role: Role | None = None, session: Session = Depends(get_session), user: User = Depends(ADMIN)):
    q = select(User)
    if role:
        q = q.where(User.role == role)
    return session.exec(q.order_by(User.id)).all()


@router.post("/users", response_model=UserOut, status_code=201)
def create_user(body: UserCreate, session: Session = Depends(get_session), admin: User = Depends(ADMIN)):
    if session.get(User, body.id):
        raise HTTPException(409, f"Id {body.id} déjà utilisé")
    email = body.email.strip().lower()
    if session.exec(select(User).where(User.email == email)).first():
        raise HTTPException(409, "Email déjà utilisé")
    if body.role in (Role.FAMILY.value, Role.STUDENT.value):
        if not body.student_id or not session.get(Student, body.student_id):
            raise HTTPException(422, "student_id valide obligatoire pour family / student")
    u = User(id=body.id, email=email, display_name=body.display_name, role=body.role,
             password_hash=hash_password(body.password), student_id=body.student_id)
    session.add(u)
    audit.log(session, actor=admin.id, actor_type="human", action="admin.user_create",
              details={"user_id": body.id, "role": body.role})
    session.commit()
    session.refresh(u)
    return u


@router.patch("/users/{user_id}", response_model=UserOut)
def update_user(user_id: str, body: UserUpdate, session: Session = Depends(get_session), admin: User = Depends(ADMIN)):
    u = session.get(User, user_id)
    if not u:
        raise HTTPException(404, "Compte introuvable")
    changes = body.model_dump(exclude_none=True)
    if "password" in changes:
        u.password_hash = hash_password(changes.pop("password"))
    if changes.pop("unlock", False):
        u.failed_attempts, u.locked_until = 0, None
    for k, val in changes.items():
        setattr(u, k, val)
    session.add(u)
    audit.log(session, actor=admin.id, actor_type="human", action="admin.user_update",
              details={"user_id": user_id, "fields": sorted(body.model_dump(exclude_none=True))})
    session.commit()
    session.refresh(u)
    return u


@router.post("/resources", response_model=Resource, status_code=201)
def create_resource(body: ResourceCreate, session: Session = Depends(get_session), admin: User = Depends(ADMIN)):
    r = Resource(**body.model_dump())
    session.add(r)
    session.flush()
    audit.log(session, actor=admin.id, actor_type="human", action="admin.resource_create", details={"resource_id": r.id})
    session.commit()
    session.refresh(r)
    return r


@router.patch("/resources/{rid}", response_model=Resource)
def update_resource(rid: int, body: ResourceUpdate, session: Session = Depends(get_session), admin: User = Depends(ADMIN)):
    r = session.get(Resource, rid)
    if not r:
        raise HTTPException(404, "Ressource introuvable")
    changes = body.model_dump(exclude_none=True)
    for k, val in changes.items():
        setattr(r, k, val)
    session.add(r)
    audit.log(session, actor=admin.id, actor_type="human", action="admin.resource_update",
              details={"resource_id": rid, "fields": sorted(changes)})
    session.commit()
    session.refresh(r)
    return r
