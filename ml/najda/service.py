"""NAJDA inference service: one entry point used by the backend (/ml API) and the orchestrator (Agent 1).

    from najda.service import get_service
    svc = get_service()                       # loads outputs/artifacts once (XGBoost + calibrated MLP)
    svc.screen([{"absence_rate_12w": 0.2, "math_mean": 7.5, ...}])
    svc.screen_events(events)                 # backend events (grades, absences, observations) -> features

Every output is a VIGILANCE SIGNAL for a human, never a diagnosis.
Missing features are allowed: the trained preprocessor imputes them with the training medians.
"""
from __future__ import annotations

import math
import os
import threading
import warnings
from datetime import date, datetime, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

from .config import NUMERIC, SHORT

warnings.filterwarnings("ignore")

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_ARTIFACTS = Path(os.getenv("NAJDA_ARTIFACTS", ROOT / "outputs" / "artifacts"))
MODEL_VERSION = "najda-v2-cascade (stage1 XGBoost calibrated + stage2 PyTorch MLP)"

# Internal class names come from the training labels. Public names avoid diagnostic wording.
PUBLIC = {"learning_disorder": "learning_difficulties", "psychological": "wellbeing", "critical_social": "social_access"}
LABEL_FR = {"learning_difficulties": "difficultés d'apprentissage", "wellbeing": "bien-être psychologique",
            "social_access": "situation sociale / accès à l'école"}
# ML class -> backend support_class and orchestrator category
SUPPORT_CLASS = {"learning_difficulties": "learning", "wellbeing": "social_wellbeing", "social_access": "attendance_access"}
CATEGORY = {"learning_difficulties": "LEARNING_SUPPORT", "wellbeing": "SOCIAL_WELLBEING",
            "social_access": "ATTENDANCE_ACCESS"}
NOTE = ("Vigilance signal produced by a statistical model trained on SYNTHETIC data. "
        "It is not a diagnosis: a school professional must review it.")

# Keywords used to turn free-text observations into the model's kw_* features (FR / EN / AR roots).
KEYWORDS = {
    "kw_reading_difficulty": ["lecture", "lire", "reading", "déchiffr", "قراءة"],
    "kw_transport": ["transport", "bus", "trajet", "loin", "distance", "retard", "déménag", "نقل"],
    "kw_family_hardship": ["frais", "argent", "travail", "travaille", "financ", "pauvre", "hardship", "fees", "صعوبات"],
    "kw_peer_conflict_or_withdrawal": ["conflit", "isolé", "seul", "harcel", "withdraw", "conflict", "bully"],
    "kw_anxiety_or_low_mood": ["fatigu", "triste", "anxi", "stress", "inquiet", "pleure", "tired", "sad", "worried"],
    "kw_irritability_or_aggression": ["agress", "colère", "irrit", "bagarre", "angry", "fight"],
}


def _nan(x):
    return float("nan") if x is None else float(x)


def _slope(values):
    if len(values) < 2:
        return float("nan")
    x = np.arange(len(values), dtype=float)
    return float(np.polyfit(x, np.asarray(values, dtype=float), 1)[0])


def _as_date(d):
    if isinstance(d, date):
        return d if not isinstance(d, datetime) else d.date()
    return datetime.fromisoformat(str(d)[:10]).date()


def features_from_events(events: list[dict], grade_level: int | None = None, previous_cases: int = 0) -> dict:
    """Approximate the model's 33 features from raw backend events.

    Weeks are counted back from the latest event. Unknown features stay NaN (imputed by the model).
    School days per week are assumed to be 5.
    """
    if not events:
        return {"grade_level": grade_level, "previous_cases": previous_cases}
    ev = [{**e, "date": _as_date(e["date"])} for e in events]
    end = max(e["date"] for e in ev)
    start12, start4 = end - timedelta(weeks=12), end - timedelta(weeks=4)
    absences = [e for e in ev if e["type"] == "absence" and e["date"] > start12]
    abs4 = [e for e in absences if e["date"] > start4]
    grades = sorted([e for e in ev if e["type"] == "grade" and e.get("value") is not None], key=lambda e: e["date"])
    texts = [str(e.get("text") or "") for e in ev if e.get("text")]
    obs30 = [e for e in ev if e["type"] in ("teacher_observation", "staff_report") and e["date"] > end - timedelta(days=30)]
    comp30 = [e for e in ev if e["type"] == "complaint" and e["date"] > end - timedelta(days=30)]

    weekly = [sum(1 for a in absences if start12 + timedelta(weeks=w) < a["date"] <= start12 + timedelta(weeks=w + 1))
              for w in range(12)]
    days = sorted(a["date"] for a in absences)
    run = best = 0
    prev = None
    for d in days:
        run = run + 1 if prev and (d - prev).days in (1, 3) else 1   # Friday -> Monday counts as consecutive
        best, prev = max(best, run), d
    mon_fri = sum(1 for d in days if d.weekday() in (0, 4))

    vals = [g["value"] for g in grades]
    recent, older = vals[-4:], vals[:-4][-8:]
    math_v = [g["value"] for g in grades if "math" in str(g.get("subject") or "").lower()]
    read_v = [g["value"] for g in grades if any(k in str(g.get("subject") or "").lower()
                                                for k in ("lecture", "français", "francais", "arabe", "reading"))]

    def mean(x):
        return float(np.mean(x)) if x else float("nan")

    low = " ".join(texts).lower()
    f = {
        "grade_level": grade_level,
        "absence_rate_12w": len(absences) / 60.0,
        "absence_rate_4w": len(abs4) / 20.0,
        "absence_slope_weekly": _slope(weekly) / 5.0,
        "max_consecutive_absences": float(best),
        "unjustified_ratio": float("nan"),
        "late_rate_4w": float("nan"),
        "monday_friday_absence_share": (mon_fri / len(days)) if days else float("nan"),
        "score_mean_recent4": mean(recent),
        "score_mean_prev8": mean(older),
        "score_delta": (mean(recent) - mean(older)) if recent and older else float("nan"),
        "score_slope": _slope(vals),
        "score_std": float(np.std(vals)) if len(vals) > 1 else float("nan"),
        "reading_mean": mean(read_v), "math_mean": mean(math_v),
        "reading_delta": float("nan"), "math_delta": float("nan"),
        "subject_gap": (abs(mean(math_v) - mean(read_v)) if math_v and read_v else float("nan")),
        "missing_assessments_ratio": float("nan"), "incomplete_exercises_rate": float("nan"),
        "participation_drop": float(any(k in low for k in ("particip", "désengag", "passif"))),
        "n_observations_30d": float(len(obs30)), "complaint_count_30d": float(len(comp30)),
        "previous_cases": float(previous_cases),
    }
    for col, keys in KEYWORDS.items():
        f[col] = float(any(k in low for k in keys))
    return f


def indicators_from_features(f: dict) -> dict:
    """The two indicators the orchestrator tracks: attendance % and math /20."""
    a = f.get("absence_rate_12w")
    m = f.get("math_mean")
    if m is None or (isinstance(m, float) and math.isnan(m)):
        m = f.get("score_mean_recent4")
    att = 100.0 * (1 - float(a)) if a is not None and not math.isnan(float(a)) else 90.0
    ms = float(m) if m is not None and not math.isnan(float(m)) else 10.0
    return {"attendance_rate": round(min(max(att, 0.0), 100.0), 1), "math_score": round(min(max(ms, 0.0), 20.0), 1)}


class ScreeningService:
    def __init__(self, artifacts: str | Path = DEFAULT_ARTIFACTS):
        from .cascade import Cascade               # torch / xgboost / shap imported only here
        self.artifacts = Path(artifacts)
        self.cascade = Cascade.load(str(self.artifacts))
        self._lock = threading.Lock()

    def info(self) -> dict:
        b = self.cascade.b
        return {"model_version": MODEL_VERSION, "artifacts": str(self.artifacts),
                "n_features": len(self.cascade.pre.columns_), "features": NUMERIC + ["area_type"],
                "stage1": {"model": "XGBoost (calibrated, recall-oriented F2 threshold)",
                           "threshold": round(float(b["stage1"]["threshold"]), 4)},
                "stage2": {"model": "PyTorch MLP multi-label " + str(b["stage2"]["mlp_arch"]),
                           "classes": [PUBLIC[s] for s in SHORT],
                           "thresholds": {PUBLIC[s]: round(float(t), 4) for s, t in zip(SHORT, b["stage2"]["thresholds"])}},
                "explanations": "SHAP TreeExplainer on stage-2 XGBoost twins", "note": NOTE}

    def _frame(self, rows: list[dict]) -> pd.DataFrame:
        df = pd.DataFrame([{c: r.get(c) for c in NUMERIC} for r in rows], dtype=float)
        df["area_type"] = [r.get("area_type") or "urban" for r in rows]
        return df

    def screen(self, rows: list[dict], explain: bool = True) -> list[dict]:
        if not rows:
            return []
        df = self._frame(rows)
        with self._lock:                            # SHAP explainers are not thread-safe
            pred = self.cascade.predict_frame(df, explain=explain)
        out = []
        for i, r in enumerate(rows):
            p = pred.iloc[i]
            classes = []
            for s in SHORT:
                name = PUBLIC[s]
                flagged = bool(p[f"flag_{s}"])
                factors = [x for x in str(p.get(f"factors_{s}", "") or "").split("|") if x] if explain else []
                classes.append({"name": name, "label_fr": LABEL_FR[name], "support_class": SUPPORT_CLASS[name],
                                "category": CATEGORY[name], "probability": float(p[f"p_{s}"]),
                                "flagged": flagged, "top_factors": factors})
            flagged = [c for c in classes if c["flagged"]]
            top = max((c["probability"] for c in flagged), default=0.0)
            priority = ("high" if top >= 0.8 or len(flagged) >= 2 else "medium") if flagged else "low"
            out.append({"id": r.get("id") or r.get("student_pseudo_id"),
                        "p_abnormal": float(p["p_abnormal"]), "abnormal": bool(p["abnormal"]),
                        "classes": classes, "flagged_categories": [c["category"] for c in flagged],
                        "priority": priority, "indicators": indicators_from_features(r),
                        "model_version": MODEL_VERSION, "note": NOTE})
        return out

    def screen_events(self, events: list[dict], grade_level: int | None = None, previous_cases: int = 0) -> dict:
        feats = features_from_events(events, grade_level, previous_cases)
        res = self.screen([feats])[0]
        res["features_used"] = {k: (None if isinstance(v, float) and math.isnan(v) else v) for k, v in feats.items()}
        return res


_service: ScreeningService | None = None
_service_lock = threading.Lock()


def get_service() -> ScreeningService:
    global _service
    with _service_lock:
        if _service is None:
            _service = ScreeningService()
    return _service


def demo_rows(n: int = 10, only_test: bool = True) -> list[dict]:
    """Rows of the synthetic dataset (test schools only by default) for demos."""
    df = pd.read_csv(ROOT / "data" / "najda_dataset_v2.csv")
    test = ROOT / "outputs" / "test_students.csv"
    if only_test and test.exists():
        df = df[df.student_pseudo_id.isin(pd.read_csv(test).student_pseudo_id)]
    cols = ["student_pseudo_id", "area_type"] + NUMERIC
    return [{k: (None if isinstance(v, float) and math.isnan(v) else v) for k, v in r.items()}
            for r in df[cols].head(n).to_dict("records")]


def dataset_row(student_pseudo_id: str) -> dict | None:
    df = pd.read_csv(ROOT / "data" / "najda_dataset_v2.csv")
    hit = df[df.student_pseudo_id == student_pseudo_id]
    if hit.empty:
        return None
    r = hit.iloc[0][["student_pseudo_id", "area_type"] + NUMERIC].to_dict()
    return {k: (None if isinstance(v, float) and math.isnan(v) else v) for k, v in r.items()}
