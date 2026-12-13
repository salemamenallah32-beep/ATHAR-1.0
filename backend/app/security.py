"""Authentification (bcrypt + JWT) et contrôle d'accès par rôle et par dossier.

ATHAR_AUTH_DISABLED=1 coupe l'authentification pour développer sans jeton (jamais en démo publique).
"""
from __future__ import annotations

import os
import warnings
from datetime import datetime, timedelta, timezone
from typing import Iterable, Optional

import bcrypt
import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlmodel import Session

from .db import get_session
from .enums import Role
from .models import Case, User
from .utils import v

JWT_ALG = "HS256"
JWT_SECRET = os.getenv("ATHAR_JWT_SECRET", "")
if not JWT_SECRET:
    JWT_SECRET = "dev-only-change-me-athar-2026-secret-key"
    warnings.warn("ATHAR_JWT_SECRET non défini : clé de développement utilisée", stacklevel=1)
HUMAN_TTL = timedelta(minutes=int(os.getenv("ATHAR_TOKEN_MINUTES", "15")))
AGENT_TTL = timedelta(hours=12)
MAX_FAILED = 5
LOCK_DURATION = timedelta(minutes=15)


def auth_disabled() -> bool:
    return os.getenv("ATHAR_AUTH_DISABLED", "0") == "1"


oauth2 = OAuth2PasswordBearer(tokenUrl="/auth/token", auto_error=False)


# ------------------------------------------------------------------ mots de passe et jetons

def hash_password(pw: str) -> str:
    return bcrypt.hashpw(pw.encode(), bcrypt.gensalt(rounds=10)).decode()


def verify_password(pw: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(pw.encode(), hashed.encode())
    except ValueError:
        return False


def create_token(user: User) -> tuple[str, int]:
    ttl = AGENT_TTL if v(user.role) == Role.AGENT.value else HUMAN_TTL
    now = datetime.now(timezone.utc)
    claims = {"sub": user.id, "role": v(user.role), "iat": now, "exp": now + ttl}
    if user.student_id:
        claims["student_id"] = user.student_id
    return jwt.encode(claims, JWT_SECRET, algorithm=JWT_ALG), int(ttl.total_seconds())


# ------------------------------------------------------------------ dépendances FastAPI

DEV_USER = User(id="dev", email="dev@local", display_name="Développement", role=Role.ADMIN, password_hash="-")


def get_current_user(token: Optional[str] = Depends(oauth2), session: Session = Depends(get_session)) -> User:
    if auth_disabled():
        return DEV_USER
    unauthorized = HTTPException(status.HTTP_401_UNAUTHORIZED, "Jeton manquant ou invalide",
                                 headers={"WWW-Authenticate": "Bearer"})
    if not token:
        raise unauthorized
    try:
        claims = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALG])
    except jwt.ExpiredSignatureError:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Jeton expiré", headers={"WWW-Authenticate": "Bearer"})
    except jwt.PyJWTError:
        raise unauthorized
    user = session.get(User, claims.get("sub"))
    if not user or not user.active:
        raise unauthorized
    return user


def require(*roles: Role | str):
    """Dépendance : l'utilisateur doit avoir l'un de ces rôles."""
    allowed = {v(r) for r in roles}

    def dep(user: User = Depends(get_current_user)) -> User:
        if auth_disabled() or v(user.role) in allowed:
            return user
        raise HTTPException(status.HTTP_403_FORBIDDEN, f"Rôle {v(user.role)} non autorisé ici")
    return dep


def is_role(user: User, *roles: Role | str) -> bool:
    return auth_disabled() or v(user.role) in {v(r) for r in roles}


def check_case_access(user: User, case: Case) -> None:
    """Moindre privilège, dossier par dossier.
    - agent et relecteur autorisé : tous les cas
    - case manager : ses cas et les cas non attribués
    - famille / étudiant : seulement le cas de leur étudiant
    """
    if auth_disabled():
        return
    role = v(user.role)
    if role in (Role.AGENT.value, Role.AUTHORIZED_REVIEWER.value):
        return
    if role == Role.CASE_MANAGER.value and case.owner in (None, user.id):
        return
    if role in (Role.FAMILY.value, Role.STUDENT.value) and user.student_id == case.student_id:
        return
    raise HTTPException(status.HTTP_403_FORBIDDEN, "Pas d'accès à ce dossier")


HUMANS_WHO_REPORT: Iterable[Role] = (Role.CASE_MANAGER, Role.TEACHER, Role.SUPPORT_STAFF, Role.AGENT)
