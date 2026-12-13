"""Plan validator - deterministic rules (same spirit as the platform API's app/services/validator.py).

R1 every action has an owner, a due date and a success criterion
R2 the success criterion is measurable (`attendance_rate >= 85`, `math_score >= 10`) so Agent 6 can check it
R3 no diagnostic / stigmatising wording anywhere in the plan
R4 every confirmed barrier is covered by at least one action (when actions carry `linked_need`)
R5 every matched resource exists in the validated catalogue (no invented resource)
"""
from __future__ import annotations

import re

from ._common import load_catalogue

FORBIDDEN = ["dyslexia", "dyscalculia", "autism", "adhd", "disorder", "handicap", "lazy", "paresseux"]
CRITERION = re.compile(r"^\s*\w+\s*(>=|<=|==|>|<)\s*-?\d+(\.\d+)?\s*$")


def run(state: dict) -> dict:
    plan = state.get("plan") or {}
    issues = []
    for a in plan.get("actions", []):
        for k in ("owner", "due", "success_criteria"):
            if not a.get(k):
                issues.append(f"R1 {a.get('id')}: missing {k}")
        sc = a.get("success_criteria")
        if sc and not CRITERION.match(sc):
            issues.append(f"R2 {a.get('id')}: success criterion '{sc}' is not measurable (use e.g. 'math_score >= 10')")
    text = str(plan).lower()
    issues += [f"R3 forbidden term: {w}" for w in FORBIDDEN if w in text]

    actions = plan.get("actions", [])
    if any("linked_need" in a for a in actions):
        covered = {a.get("linked_need") for a in actions}
        n_conf = len((state.get("barrier_report") or {}).get("confirmed", []))
        missing = [f"N-{i}" for i in range(1, n_conf + 1) if f"N-{i}" not in covered]
        issues += [f"R4 confirmed barrier {m} has no action" for m in missing]

    known = {r["resource_id"] for r in load_catalogue()}
    issues += [f"R5 unknown resource {m.get('resource_id')}" for m in state.get("matches", [])
               if m.get("resource_id") not in known]
    return {"validation": {"passed": not issues, "issues": issues}}
