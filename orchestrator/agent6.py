"""Agent 6: Follow-up & Progress Evaluator.

It PROPOSES (maintain / adapt / reassess / close); a human decides at Lock 4.
Numbers and the proposal come from plain rules, so every decision can be explained.
An LLM may only polish the summary sentence, and it is guarded and optional.
"""
import copy
import operator
import re

from schemas import CAUSAL_PHRASES, FORBIDDEN_TERMS

DEFAULT_TARGETS = ["attendance_rate >= 85", "math_score >= 10"]   # used when the plan has no usable criteria
BLOCKED = {"delayed", "not_available"}

# Safe parser for criteria like "math_score >= 10". No eval(), so a weird string can never run code.
_CRITERION = re.compile(r"^\s*(\w+)\s*(>=|<=|==|>|<)\s*(-?\d+(?:\.\d+)?)\s*$")
_OPS = {">=": operator.ge, "<=": operator.le, ">": operator.gt, "<": operator.lt, "==": operator.eq}


def parse_criterion(text):
    m = _CRITERION.match(text or "")
    return (m.group(1), m.group(2), float(m.group(3))) if m else None


def criterion_met(crit, indicators):
    metric, op, value = crit
    return metric in indicators and _OPS[op](indicators[metric], value)


def template_summary(d_att, d_math, done, total):
    return (f"Attendance {d_att:+.0f} pts and math {d_math:+.1f} since the plan started; "
            f"{done}/{total} actions completed. These changes occurred alongside the interventions "
            f"and cannot be attributed to them with certainty.")


def safe_llm_summary(llm, facts, fallback):
    """Ask the LLM to word the summary. Anything suspicious (error, causal claim, diagnosis) falls back."""
    if llm is None:
        return fallback
    prompt = ("Write 2 neutral sentences summarising these follow-up facts for a school counselor. "
              "Report changes that happened alongside the actions. NEVER claim the actions caused them. "
              "Never mention diagnoses or health conditions.\n" + str(facts))
    try:
        text = llm(prompt)
    except Exception:
        return fallback
    if not isinstance(text, str) or not text.strip() or len(text) > 600:
        return fallback
    low = text.lower()
    if any(p in low for p in CAUSAL_PHRASES) or any(w in low for w in FORBIDDEN_TERMS):
        return fallback
    return text.strip()


def evaluate(state, llm=None):
    base = state["baseline_indicators"]
    fu = state["followup_data"]
    now = fu["indicators"]

    # 1. what changed since the plan started
    deltas = {k: round(now[k] - base[k], 2) for k in base if k in now}
    d_att, d_math = deltas.get("attendance_rate", 0), deltas.get("math_score", 0)
    better = [k for k, v in deltas.items() if v > 0]
    worse = [k for k, v in deltas.items() if v < 0]

    # 2. did the planned actions happen?
    plan_actions = state.get("plan", {}).get("actions", [])
    updates = {a["id"]: a["status"] for a in fu.get("actions", [])}
    statuses = {a["id"]: updates.get(a["id"], "not_reported") for a in plan_actions} or dict(updates)
    counted = {i: s for i, s in statuses.items() if s != "cancelled"}
    done = sum(s == "done" for s in counted.values())
    total = len(counted)

    # 3. were the plan's own success criteria reached?
    results = []
    for a in plan_actions:
        crit = parse_criterion(a.get("success_criteria"))
        if crit:
            results.append({"action_id": a["id"], "criterion": a["success_criteria"],
                            "met": criterion_met(crit, now)})
    if not results:                                         # fall back to default targets
        for t in DEFAULT_TARGETS:
            results.append({"action_id": None, "criterion": t, "met": criterion_met(parse_criterion(t), now)})
    all_met = all(r["met"] for r in results)

    # 4. alerts for the staff
    alerts = [f"{i}: {s.replace('_', ' ')}" for i, s in statuses.items()
              if s in BLOCKED or s == "not_reported"]
    alerts += [f"new signal: {s}" for s in fu.get("new_signals", [])]
    alerts += [f"{k} decreased by {abs(v):g}" for k, v in deltas.items() if v < 0]

    # 5. the proposal, in priority order (first rule that matches wins)
    blocked = [i for i, s in statuses.items() if s in BLOCKED]
    if fu.get("new_signals"):
        proposal, reasons = "reassess", ["new signal(s) reported: " + ", ".join(fu["new_signals"])]
    elif all_met and total and done == total:
        proposal, reasons = "close", ["all success criteria are met", "all actions are completed"]
    elif all_met:
        proposal, reasons = "maintain", ["success criteria met but actions are still open: keep monitoring"]
    elif blocked:
        proposal, reasons = "adapt", [f"action(s) blocked ({', '.join(blocked)}): the plan needs another route"]
    elif worse and not better:
        proposal, reasons = "adapt", ["indicators got worse: " + ", ".join(worse)]
    elif better:
        proposal, reasons = "maintain", ["progress on " + ", ".join(better) + " but targets not reached yet"]
    else:
        proposal, reasons = "adapt", ["no measurable progress"]

    summary = safe_llm_summary(
        llm, {"changes": deltas, "actions_done": f"{done}/{total}", "proposal": proposal},
        template_summary(d_att, d_math, done, total))

    # 6. keep the Student Support Profile up to date
    profile = copy.deepcopy(state.get("support_profile") or {"history": []})
    for iv in profile.get("interventions", []):
        if iv.get("id") in updates:
            iv["status"] = updates[iv["id"]]
    profile.setdefault("history", []).append(
        {"event": "followup_review", "proposal": proposal, "changes": deltas})

    return {"progress_report": {
                "attendance_change": d_att, "math_change": d_math,
                "actions_done": f"{done}/{total}", "proposal": proposal, "summary": summary,
                "reasons": reasons, "alerts": alerts, "criteria_results": results,
                "action_statuses": statuses},
            "support_profile": profile}
