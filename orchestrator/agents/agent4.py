"""Agent 4 adapter - Expert & Resource Matcher (agents/agent4_expert_matcher).

Runs the deterministic weighted matcher against the VALIDATED resource catalogue
(orchestrator/data/resources_catalogue.json, same sample resources as the platform API seed).
Only catalogue resources can be returned: nothing is invented. A need with no candidate goes to unmet_needs.
"""
from __future__ import annotations

import os

from ._common import load_catalogue
from agent3_support_planner.agent3 import _rule_for
from agent4_expert_matcher import ExpertMatcherInput, run_agent4

MIN_SCORE = 0.5


def _requirements(plan: dict) -> tuple[list[dict], list[dict], dict]:
    """Requirements from Agent 3, or derived from the action text (human-edited or stub plans)."""
    reqs, refs, need_text = [], [], {}
    for a in plan.get("actions", []):
        need_text[a.get("linked_need") or a["id"]] = f"{a.get('what', '')} {a.get('linked_need', '')}".lower()
    if plan.get("expert_matching_requirements") and plan.get("referrals"):
        for r in plan["referrals"]:
            need_text.setdefault(r["linked_need"], "")
            need_text[r["linked_need"]] += " " + f"{r.get('reason', '')}".lower()
        return plan["expert_matching_requirements"], plan["referrals"], need_text
    for i, a in enumerate(plan.get("actions", []), 1):
        domain = a.get("expert_domain") or _rule_for(a.get("what", ""))[2]
        refs.append({"referral_id": f"REF-{i:03d}", "linked_need": a["id"], "referral_type": "SUPPORT_SERVICE",
                     "reason": a.get("what", ""), "recommended_expert_domain": domain})
        reqs.append({"requirement_id": f"REQ-{i:03d}", "linked_referral": f"REF-{i:03d}", "expert_domain": domain})
        need_text[a["id"]] = a.get("what", "").lower()
    return reqs, refs, need_text


def run(state: dict) -> dict:
    plan = state.get("plan") or {}
    catalogue = load_catalogue()
    by_id = {r["resource_id"]: r for r in catalogue}
    reqs, refs, need_text = _requirements(plan)
    result = run_agent4(ExpertMatcherInput(
        case_id=state.get("case_id", "CASE"), referral_recommendations=refs, matching_requirements=reqs,
        matching_constraints={"preferred_governorate": os.getenv("ATHAR_GOVERNORATE", "Tunis"),
                              "preferred_languages": ["AR", "FR"], "preferred_modality": "ANY"},
        available_resources=catalogue))

    ref_need = {r["referral_id"]: r["linked_need"] for r in refs}
    matches, unmet = [], []
    for rr in result.requirement_results:
        text = need_text.get(ref_need.get(rr.linked_referral, ""), "")
        # tie-break by how well the resource's supported needs fit the need text
        cands = sorted(rr.matched_resources,
                       key=lambda m: (m.matching_score + 0.05 * sum(k in text for k in by_id[m.resource_id]["supported_needs"])),
                       reverse=True)
        best = next((m for m in cands if m.matching_score >= MIN_SCORE), None)
        if best is None:
            unmet.append(f"{rr.requirement_id}: no validated resource ({rr.matching_status})")
            continue
        res = by_id[best.resource_id]
        matches.append({"resource_id": best.resource_id, "name": best.resource_name, "why": best.rationale,
                        "access_conditions": res["resource_description"], "contact": res.get("contact_information"),
                        "score": best.matching_score, "verification_status": best.verification_status,
                        "requirement_id": rr.requirement_id, "expert_domain": best.expert_domain,
                        "backend_resource_id": res.get("backend_resource_id")})
    return {"matches": matches, "unmet_needs": unmet}
