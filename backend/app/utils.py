from enum import Enum
from typing import Any

from sqlmodel import Session, select


def v(x: Any) -> Any:
    """Valeur brute d'un enum (les enums Python ne se hashent pas comme leur valeur)."""
    return x.value if isinstance(x, Enum) else x


def next_case_id(session: Session, year: int = 2026) -> str:
    from .models import Case
    prefix = f"CASE-{year}-"
    ids = session.exec(select(Case.id).where(Case.id.startswith(prefix))).all()
    n = max((int(i.removeprefix(prefix)) for i in ids), default=0) + 1
    return f"{prefix}{n:03d}"


def next_student_id(session: Session) -> str:
    from .models import Student
    ids = session.exec(select(Student.id)).all()
    n = max((int(i.removeprefix("STU-")) for i in ids if i.startswith("STU-")), default=0) + 1
    return f"STU-{n:04d}"
