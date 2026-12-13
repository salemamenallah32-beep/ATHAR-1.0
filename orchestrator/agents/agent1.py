"""Agent 1 - Detection & questionnaire drafting, backed by the NAJDA ML/DL cascade.

Where the student data comes from (first that works):
  1. state["features"]                - feature row sent when the case was opened
  2. the platform API (backend)       - GET /ml/students/{student_id}/screen (real events in the DB)
  3. the synthetic NAJDA dataset      - student_id like STU-00042
  4. demo fallback                    - first flagged student of the held-out TEST schools
The model only flags; the surveys it drafts are neutral and go through human Lock 1.
"""
from __future__ import annotations

import re
import zlib

from ._common import backend_get, backend_url  # noqa: F401  (also sets sys.path)

# Neutral question bank per category (never a diagnosis, never a score).
QUESTIONS = {
    "ATTENDANCE_ACCESS": {
        "family": ["How does the student usually get to school, and how long does the trip take?",
                   "Has anything changed recently at home (move, schedule, new responsibilities)?"],
        "teacher": ["On which days or lessons are absences or late arrivals most frequent?"],
        "staff": ["Is any transport or schedule arrangement already in place for this student?"],
    },
    "LEARNING_SUPPORT": {
        "family": ["Does the student mention a subject they find hard at the moment?"],
        "teacher": ["In which subject or type of exercise does the student struggle most?",
                    "Has the student's participation in class changed recently?"],
        "staff": ["Is any tutoring or academic support already assigned?"],
    },
    "SOCIAL_WELLBEING": {
        "family": ["How does the student seem at home lately (sleep, mood, energy)?"],
        "teacher": ["Have you noticed changes in how the student relates to classmates?"],
        "staff": ["Has the student asked to talk to someone at school recently?"],
    },
    "ACCESSIBILITY": {
        "family": ["Does the student need any adaptation to see, hear or move around comfortably?"],
        "teacher": ["Does the student have difficulty reading the board or written material?"],
        "staff": ["Is any classroom adaptation already recorded for this student?"],
    },
}
GENERIC = {"family": "Is there anything you would like the school to know to support the student?",
           "teacher": "What has worked well with this student so far?",
           "staff": "Which school services has the student used this term?"}


def _service():
    from najda.service import get_service
    return get_service()


def _screen(state: dict) -> tuple[dict, str]:
    sid = state.get("student_id")
    if state.get("features"):
        return _service().screen([state["features"]])[0], "features_provided"
    if sid and backend_url():
        try:
            return backend_get(f"/ml/students/{sid}/screen"), "platform_api"
        except Exception:
            pass
    if sid and re.fullmatch(r"STU-\d{5}", sid):
        from najda.service import dataset_row
        row = dataset_row(sid)
        if row:
            return _service().screen([row])[0], "najda_dataset"
    # demo: pick a flagged held-out student, stable per case id
    from najda.service import demo_rows
    rows = demo_rows(40)
    res = [r for r in _service().screen(rows, explain=True) if r["abnormal"]]
    pick = res[zlib.crc32(str(state.get("case_id", "")).encode()) % len(res)] if res else _service().screen(rows[:1])[0]
    return pick, "demo_dataset"


def run(state: dict) -> dict:
    ml, source = _screen(state)
    flagged = [c for c in ml["classes"] if c["flagged"]]
    categories = [c["category"] for c in flagged]
    signals = [{"signal": f, "source": "najda_ml_stage2", "evidence": f"{c['name']} p={c['probability']:.2f}"}
               for c in flagged for f in c["top_factors"]]
    if ml["abnormal"] and not signals:
        signals = [{"signal": "stage1_needs_attention", "source": "najda_ml_stage1",
                    "evidence": f"p={ml['p_abnormal']:.2f}"}]

    surveys = []
    if ml["abnormal"]:
        missing = (state.get("barrier_report") or {}).get("missing_info", [])
        for role in ("family", "teacher", "staff"):
            qs = [q for cat in (categories or ["LEARNING_SUPPORT"]) for q in QUESTIONS[cat][role]]
            if role == "family":
                qs += [f"Could you tell us more about: {m}?" for m in missing]
            qs.append(GENERIC[role])
            surveys.append({"to": role, "questions": list(dict.fromkeys(qs))})

    return {"situation_report": {
                "signal_detected": bool(ml["abnormal"]),
                "indicators": ml["indicators"],
                "signals": signals,
                "categories": categories,
                "priority": ml.get("priority"),
                "ml": {"p_abnormal": ml["p_abnormal"], "classes": ml["classes"], "data_source": source,
                       "student_id": ml.get("id") or state.get("student_id"),
                       "model_version": ml["model_version"], "note": ml["note"]}},
            "surveys": surveys}
