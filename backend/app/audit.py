from typing import Any, Optional

from sqlmodel import Session

from .models import AuditLog


def log(session: Session, *, actor: str, actor_type: str, action: str,
        case_id: Optional[str] = None, details: Optional[dict[str, Any]] = None,
        model_version: Optional[str] = None) -> None:
    """Ajoute une ligne d'audit (commit fait par l'appelant)."""
    session.add(AuditLog(actor=actor, actor_type=actor_type, action=action, case_id=case_id,
                         details=details or {}, model_version=model_version))
