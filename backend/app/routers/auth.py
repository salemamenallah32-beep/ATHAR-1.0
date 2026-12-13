"""Connexion, jeton JWT, orientation par rôle."""
from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import OAuth2PasswordRequestForm
from sqlmodel import Session, select

from .. import audit
from ..db import get_session
from ..models import User, utcnow
from ..schemas import LoginIn, PasswordChange, TokenOut, UserOut
from ..security import (LOCK_DURATION, MAX_FAILED, create_token, get_current_user, hash_password,
                        verify_password)
from ..utils import v

router = APIRouter(prefix="/auth", tags=["auth"])

HOME = {
    "case_manager": "/cases", "authorized_reviewer": "/cases", "teacher": "/me/classes",
    "support_staff": "/me/actions", "follow_up_staff": "/me/actions", "family": "/me/student",
    "student": "/me/student", "leadership": "/dashboard/trends", "admin": "/admin/users", "agent": "/cases",
}
BAD = "Email ou mot de passe incorrect"


def _aware(dt):
    from datetime import timezone
    return dt if dt is None or dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def _login(session: Session, email: str, password: str) -> TokenOut:
    user = session.exec(select(User).where(User.email == email.strip().lower())).first()
    now = utcnow()
    if not user or not user.active:
        audit.log(session, actor=email[:80], actor_type="human", action="auth.login_failed", details={"reason": "unknown"})
        session.commit()
        raise HTTPException(401, BAD)
    if user.locked_until and _aware(user.locked_until) > now:
        raise HTTPException(423, "Compte bloqué après trop d'échecs, réessayez dans 15 minutes")
    if not verify_password(password, user.password_hash):
        user.failed_attempts += 1
        if user.failed_attempts >= MAX_FAILED:
            user.locked_until, user.failed_attempts = now + LOCK_DURATION, 0
        session.add(user)
        audit.log(session, actor=user.id, actor_type="human", action="auth.login_failed",
                  details={"locked": user.locked_until is not None and _aware(user.locked_until) > now})
        session.commit()
        raise HTTPException(401, BAD)
    user.failed_attempts, user.locked_until, user.last_login_at = 0, None, now
    session.add(user)
    audit.log(session, actor=user.id, actor_type="human", action="auth.login")
    session.commit()
    token, ttl = create_token(user)
    return TokenOut(access_token=token, expires_in=ttl, user_id=user.id, role=v(user.role),
                    display_name=user.display_name, student_id=user.student_id, home=HOME.get(v(user.role), "/"))


@router.post("/login", response_model=TokenOut)
def login(body: LoginIn, session: Session = Depends(get_session)):
    """Connexion JSON (dashboard, agents). Réponse : jeton + rôle + page d'accueil."""
    return _login(session, body.email, body.password)


@router.post("/token", response_model=TokenOut, include_in_schema=True)
def token(form: OAuth2PasswordRequestForm = Depends(), session: Session = Depends(get_session)):
    """Même chose en formulaire OAuth2 : c'est ce qu'utilise le bouton « Authorize » de /docs."""
    return _login(session, form.username, form.password)


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    return user


@router.post("/change-password", status_code=204)
def change_password(body: PasswordChange, user: User = Depends(get_current_user),
                    session: Session = Depends(get_session)):
    db_user = session.get(User, user.id)
    if not db_user or not verify_password(body.current_password, db_user.password_hash):
        raise HTTPException(401, "Mot de passe actuel incorrect")
    db_user.password_hash = hash_password(body.new_password)
    session.add(db_user)
    audit.log(session, actor=user.id, actor_type="human", action="auth.password_changed")
    session.commit()
