"""Agent 3 adapter - Multidisciplinary Support Planner (agents/agent3_support_planner).

Builds the planner input from the validated barrier report (plus, on a re-run, the validator issues, the
human comment and the follow-up report as constraints), runs Gemini when GEMINI_API_KEY is set or the
deterministic planner otherwise, and converts the SupportPlan into the orchestrator's plan contract.
"""
from __future__ import annotations

import re

from . import _common  # noqa: F401  (sys.path)
from agent3_support_planner import SupportPlannerInput, plan_for
from agent3_support_planner.agent3 import _rule_for

FORBIDDEN = ["dyslexia", "dyscalculia", "autism", "adhd", "disorder", "handicap"]
CRITERION = re.compile(r"^\s*(attendance_rate|math_score)\s*(>=|<=|>|<|==)\s*\d+(\.\d+)?\s*$")
DOMAIN_CRITERION = {"SOCIAL_SUPPORT": "attendance_rate >= 85", "LEARNING_SUPPORT": "math_score >= 10"}


def build_input(state: dict) -> SupportPlannerInput:
    sr = state.get("situation_report") or {}
    br = state.get("barrier_report") or {}
    ml = sr.get("ml") or {}
    factors = [{"factor_id": f"F-{i}", "factor": c["factor"], "source": c.get("source", "survey"),
                "evidence": c.get("evidence") or c.get("source", "survey answer")}
               for i, c in enumerate(br.get("confirmed", []), 1)]
    needs = [{"need_id": f"N-{i}", "need": f"{c['factor'].replace('_', ' ')} barrier", "linked_factor": f"F-{i}"}
             for i, c in enumerate(br.get("confirmed", []), 1)]
    n0 = len(needs)
    needs += [{"need_id": f"N-{n0 + i}", "need": f"{h['factor'].replace('_', ' ')} (to confirm)",
               "linked_factor": h["factor"]} for i, h in enumerate(br.get("hypotheses", []), 1)]
    constraints = list((state.get("validation") or {}).get("issues", []))
    hd = state.get("human_decision") or {}
    if hd.get("comment"):
        constraints.append(f"reviewer comment: {hd['comment']}")
    pr = state.get("progress_report") or {}
    constraints += [f"follow-up alert: {a}" for a in pr.get("alerts", [])]
    return SupportPlannerInput(
        case_id=state.get("case_id", "CASE"),
        student_support_profile={"school_level": "unknown", "support_categories": sr.get("categories", []),
                                 "observed_signals": [s.get("signal", "") for s in sr.get("signals", [])][:8],
                                 "review_category": "NEEDS_FURTHER_REVIEW",
                                 "risk_score": ml.get("p_abnormal")},
        confirmed_factors=factors, student_needs=needs, constraints=constraints,
        unknown_information=br.get("unknown", []))


def to_contract(plan, source: str, attempt: int = 0) -> dict:
    req_by_need = {}
    for ref in plan.referral_recommendations:
        req_by_need.setdefault(ref.linked_need, ref.recommended_expert_domain)
    obj_by_need = {o.linked_need: o for o in plan.objectives}
    actions = []
    for a in plan.support_actions:
        domain = req_by_need.get(a.linked_need) or _rule_for(a.action)[2]
        target = obj_by_need.get(a.linked_need).target if a.linked_need in obj_by_need else ""
        crit = next((c for c in (a.progress_indicator, target) if c and CRITERION.match(c)), None)
        crit = crit or DOMAIN_CRITERION.get(domain, "attendance_rate >= 85")
        actions.append({"id": a.action_id, "what": a.action, "owner": a.responsible_role,
                        "due": "2 weeks" if a.priority == "HIGH" else "4 weeks", "success_criteria": crit,
                        "priority": a.priority, "frequency": a.frequency, "linked_need": a.linked_need,
                        "expert_domain": domain, "expected_outcome": a.expected_outcome})
    return {"plan": {
        "plan_id": f"{plan.plan_id}-v{attempt + 1}", "summary": plan.plan_summary, "source": source,
        "objectives": [o.objective for o in plan.objectives] or [plan.plan_summary],
        "actions": actions,
        "referrals": [r.model_dump() for r in plan.referral_recommendations],
        "expert_matching_requirements": [r.model_dump() for r in plan.expert_matching_requirements],
        "roadmap": [s.model_dump() for s in plan.follow_up_roadmap.steps],
        "monitoring": plan.monitoring_recommendations.model_dump(),
        "human_review": plan.human_review.model_dump()}}


def run(state: dict) -> dict:
    inp = build_input(state)
    plan, source = plan_for(inp)
    out = to_contract(plan, source, state.get("validator_runs", 0))
    if any(w in str(out).lower() for w in FORBIDDEN) and source != "rules":   # LLM wording slipped: redo with rules
        from agent3_support_planner import deterministic_support_plan
        out = to_contract(deterministic_support_plan(inp), "rules", state.get("validator_runs", 0))
    return out
