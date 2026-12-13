"""Check that a real agent fits the team contract.

    python check_agent.py agent2      check one agent
    python check_agent.py             check every agent found in agents/
"""
import sys
import time

from pydantic import ValidationError

import orchestrator as o
from registry import NAMES, load_real
from schemas import OUTPUT_MODELS, check

FULL = {"family": {"transport": "difficult"}, "teacher": {"math": "struggling"},
        "staff": {"tutoring": "none"}}


def sample_state(name):
    """A realistic input: run the stub agents that come BEFORE this one."""
    s = {"case_id": "CHECK-001", "survey_responses": FULL}
    for prev in NAMES[:NAMES.index(name)]:
        s.update(o.AGENT_NODES[prev](s))
    return s


def check_one(name, package="agents"):
    overrides, _ = load_real(package, forced=set())
    if name not in overrides:
        return False, [f"{package}/{name}.py not found or has no run(state). Expected: def run(state: dict) -> dict"]
    state = sample_state(name)
    t0 = time.time()
    try:
        out = overrides[name](state)
    except Exception as e:
        return False, [f"crashed: {type(e).__name__}: {e}"]
    if not isinstance(out, dict):
        return False, ["run() must return a dict"]
    msgs = [f"returned keys: {sorted(out)} ({time.time() - t0:.2f}s)"]
    if name in OUTPUT_MODELS:
        try:
            check(name, out)
        except ValidationError as e:
            msgs += [f"  - {'.'.join(str(x) for x in err['loc'])}: {err['msg']}" for err in e.errors()]
            return False, msgs
    extra = [k for k in out if k in ("audit", "status", "validator_runs")]
    if extra:
        msgs.append(f"note: remove {extra}, the orchestrator handles those")
    return True, msgs


if __name__ == "__main__":
    names = sys.argv[1:] or [n for n, src in load_real(forced=set())[1].items() if src == "real"]
    if not names:
        print("No real agents found in agents/ yet.")
    failed = False
    for n in names:
        ok, msgs = check_one(n)
        failed |= not ok
        print(("PASS " if ok else "FAIL ") + n)
        for m in msgs:
            print("   ", m)
    sys.exit(1 if failed else 0)
