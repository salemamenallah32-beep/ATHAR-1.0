"""ML / DL screening (NAJDA cascade) exposed by the platform API.

Stage 1 (machine learning): calibrated XGBoost, normal vs needs-attention (recall-oriented threshold).
Stage 2 (deep learning):    PyTorch multi-label MLP, 3 support classes, with SHAP explanations.

The model lives in ../ml (package `najda`). If its dependencies (torch, xgboost, shap) are not installed,
the rest of the API keeps working and these endpoints answer 503.
Outputs are vigilance signals for a human reviewer, never diagnoses; every screening is audited.
"""
from __future__ import annotations

import os
import re
import sys
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlmodel import Session, select

from .. import audit
from ..db import get_session
from ..enums import Role
from ..models import Case, Event, Student, User
from ..security import require
from ..utils import v

ML_DIR = Path(os.getenv("NAJDA_ML_DIR", Path(__file__).resolve().parents[3] / "ml"))
router = APIRouter(prefix="/ml", tags=["ml"])
_import_error: str | None = None


def service():
    """Load the cascade once (lazy, so the API starts even without the ML stack)."""
    global _import_error
    if str(ML_DIR) not in sys.path:
        sys.path.insert(0, str(ML_DIR))
    try:
        from najda.service import get_service
        return get_service()
    except Exception as e:  # missing torch / artifacts
        _import_error = f"{type(e).__name__}: {e}"
        raise HTTPException(503, f"ML model unavailable ({_import_error}). Install ml/requirements.txt "
                                 f"and run `python train.py` in ml/.")


class ScreenIn(BaseModel):
    rows: list[dict[str, Any]] = Field(min_length=1, max_length=500,
                                       description="Feature rows (see GET /ml/info for names); missing keys are imputed")
    explain: bool = True


def _grade_level(grade: str | None) -> int | None:
    m = re.search(r"\d+", grade or "")
    n = int(m.group()) if m else None
    return n if n is not None and 1 <= n <= 9 else None


@router.get("/info")
def info(user: User = Depends(require(Role.CASE_MANAGER, Role.AUTHORIZED_REVIEWER, Role.AGENT,
                                      Role.ADMIN, Role.LEADERSHIP))):
    return service().info()


@router.post("/screen")
def screen(body: ScreenIn, session: Session = Depends(get_session),
           user: User = Depends(require(Role.CASE_MANAGER, Role.AUTHORIZED_REVIEWER, Role.AGENT))):
    svc = service()
    results = svc.screen(body.rows, explain=body.explain)
    audit.log(session, actor=user.id, actor_type=v(user.role), action="ml_screen_batch",
              details={"rows": len(body.rows), "flagged": sum(r["abnormal"] for r in results)},
              model_version=svc.info()["model_version"])
    session.commit()
    return results


@router.get("/demo")
def demo(n: int = 10, user: User = Depends(require(Role.CASE_MANAGER, Role.AUTHORIZED_REVIEWER, Role.AGENT))):
    """Screen n synthetic students from the held-out TEST schools (never seen in training)."""
    svc = service()
    from najda.service import demo_rows
    return svc.screen(demo_rows(max(1, min(n, 100))))


@router.get("/students/{student_id}/screen")
def screen_student(student_id: str, session: Session = Depends(get_session),
                   user: User = Depends(require(Role.CASE_MANAGER, Role.AUTHORIZED_REVIEWER, Role.AGENT))):
    """Build the features from the student's events (absences, grades, observations) and screen them."""
    st = session.get(Student, student_id)
    if not st:
        raise HTTPException(404, "unknown student")
    if not st.consents.get("academic_records", False):
        raise HTTPException(409, "no consent for academic_records: screening not allowed")
    events = [e.model_dump() for e in session.exec(select(Event).where(Event.student_id == student_id)).all()]
    for e in events:
        e["type"] = v(e["type"])
    previous = len(session.exec(select(Case).where(Case.student_id == student_id)).all())
    svc = service()
    res = svc.screen_events(events, _grade_level(st.grade), previous)
    res["id"] = student_id
    res["n_events"] = len(events)
    audit.log(session, actor=user.id, actor_type=v(user.role), action="ml_screen_student",
              details={"student_id": student_id, "abnormal": res["abnormal"],
                       "flagged": res["flagged_categories"]}, model_version=res["model_version"])
    session.commit()
    return res
