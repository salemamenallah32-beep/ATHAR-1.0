"""Agent 2 - Barrier (cause) analysis from the family / teacher / staff answers.

Deterministic first: keywords in the answers confirm a factor, an ML category that nobody confirmed stays an
UNCONFIRMED hypothesis, "I don't know" answers go to `unknown`. When GEMINI_API_KEY is set, Gemini may add
hypotheses; they are re-checked (allowed factor, neutral wording, always "unconfirmed") before being kept.
Confirmed factors are never taken from the LLM: only a respondent can confirm a barrier.
"""
from __future__ import annotations

import json

from ._common import flatten, gemini_json

FACTORS = {
    "transport": ("transport", "bus", "trip", "trajet", "distance", "far", "loin", "late", "retard", "commute", "move", "déménag"),
    "pedagogical": ("math", "reading", "lecture", "fraction", "exercise", "struggl", "lesson", "homework", "devoir", "tutor"),
    "socio_economic": ("fee", "frais", "money", "argent", "job", "work", "travail", "financ", "cost", "afford"),
    "accessibility": ("see", "vision", "board", "tableau", "hear", "glasses", "lunettes", "wheelchair", "mobility"),
    "school_environment": ("classmate", "bully", "harcel", "conflict", "isolat", "alone", "teacher relation"),
}
NEGATIVE = ("no", "non", "none", "nothing", "aucun", "rien", "fine", "ok", "normal", "false", "pas de")
DONT_KNOW = ("don't know", "dont know", "do not know", "je ne sais pas", "not sure", "unknown", "?")
CATEGORY_FACTOR = {"ATTENDANCE_ACCESS": "transport", "LEARNING_SUPPORT": "pedagogical",
                   "SOCIAL_WELLBEING": "school_environment", "ACCESSIBILITY": "accessibility"}
ALLOWED = set(FACTORS) | {"other"}
FORBIDDEN = ["dyslexia", "dyscalculia", "autism", "adhd", "disorder", "handicap", "diagnos"]


def _answers(resp):
    """Yield (question/key, answer text) pairs from any answer structure."""
    if isinstance(resp, dict):
        for k, v in resp.items():
            yield str(k).lower(), flatten(v)
    elif isinstance(resp, list):
        for i, v in enumerate(resp):
            yield f"q{i}", flatten(v)
    elif resp:
        yield "", flatten(resp)


def _is_negative(text: str) -> bool:
    t = text.strip()
    return t in NEGATIVE or any(t.startswith(n + " ") for n in NEGATIVE)


def analyse(state: dict) -> dict:
    responses = state.get("survey_responses") or {}
    confirmed, unknown, seen = [], [], set()
    for role in ("family", "teacher", "staff"):
        for key, ans in _answers(responses.get(role)):
            if any(d in ans for d in DONT_KNOW):
                unknown.append(f"{role}: {key or 'answer'} (did not know)")
                continue
            if _is_negative(ans):
                continue
            # a short key is a topic label ("transport"); a long key is the question itself and is ignored,
            # so a neutral question never confirms a barrier on its own
            text = f"{key} {ans}" if len(key) <= 25 else ans
            for factor, keys in FACTORS.items():
                if any(k in text for k in keys) and (factor, role) not in seen:
                    seen.add((factor, role))
                    confirmed.append({"factor": factor, "source": f"{role}_survey", "evidence": f"{key}: {ans}"[:160]})

    confirmed_f = {c["factor"] for c in confirmed}
    cats = (state.get("situation_report") or {}).get("categories", [])
    hypotheses = [{"factor": CATEGORY_FACTOR[c], "reason": f"ML signal in {c.lower()} not confirmed by respondents yet",
                   "status": "unconfirmed"}
                  for c in cats if c in CATEGORY_FACTOR and CATEGORY_FACTOR[c] not in confirmed_f]

    sources = {}
    for c in confirmed:
        sources.setdefault(c["factor"], set()).add(c["source"])
    agree = any(len(s) >= 2 for s in sources.values())
    confidence = "high" if agree else ("medium" if confirmed else "low")
    missing = [] if confirmed else ["the main difficulty the student faces at the moment"]
    return {"confirmed": confirmed, "hypotheses": hypotheses, "unknown": unknown, "missing_info": missing,
            "contradictions": [], "confidence": confidence, "schema_ok": True, "method": "rules"}


def _llm_hypotheses(state: dict, report: dict) -> list[dict]:
    system = ("You help a school counselor. From survey answers, propose at most 3 POSSIBLE barriers "
              "(hypotheses) that are not already confirmed. Never diagnose, never name a medical or "
              "psychological condition. Answer JSON: {\"hypotheses\": [{\"factor\": one of "
              f"{sorted(ALLOWED)}, \"reason\": short neutral sentence}}]}}")
    user = json.dumps({"answers": state.get("survey_responses"), "already_confirmed": [c["factor"] for c in report["confirmed"]]},
                      ensure_ascii=False, default=str)
    out = gemini_json(system, user) or {}
    kept = []
    for h in out.get("hypotheses", [])[:3]:
        f, reason = str(h.get("factor", "")), str(h.get("reason", ""))[:200]
        if f in ALLOWED and reason and not any(w in reason.lower() for w in FORBIDDEN):
            kept.append({"factor": f, "reason": reason, "status": "unconfirmed", "origin": "llm"})
    return kept


def run(state: dict) -> dict:
    report = analyse(state)
    extra = _llm_hypotheses(state, report)
    if extra:
        have = {h["factor"] for h in report["hypotheses"]} | {c["factor"] for c in report["confirmed"]}
        report["hypotheses"] += [h for h in extra if h["factor"] not in have]
        report["method"] = "rules+gemini"
    return {"barrier_report": report}
