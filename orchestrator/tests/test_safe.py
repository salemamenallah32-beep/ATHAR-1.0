import os
import sys
import time

import pytest
from fastapi.testclient import TestClient
from langgraph.types import Command

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import orchestrator as o  # noqa: E402
from api import create_app  # noqa: E402
from orchestrator import build_graph  # noqa: E402

FULL = {"family": {"transport": "difficult"}, "teacher": {"math": "struggling"},
        "staff": {"tutoring": "none"}}
GOOD = {"barrier_report": {"confirmed": [{"factor": "transport", "source": "family_survey"}]}}
DYSLEXIA = {"barrier_report": {"hypotheses": [{"factor": "pedagogical", "reason": "possible dyslexia"}]}}


def run_to_cause_lock(overrides):
    graph = build_graph(overrides)
    cfg = {"configurable": {"thread_id": "S"}, "recursion_limit": 50}
    graph.invoke({"case_id": "S"}, cfg)
    graph.invoke(Command(resume={"action": "approve"}), cfg)
    graph.invoke(Command(resume=FULL), cfg)
    return graph.get_state(cfg)


def actors(snap, node):
    return [a["actor"] for a in snap.values["audit"] if a["node"] == node]


def test_retry_succeeds_and_agent_sees_what_was_wrong():
    calls = []

    def flaky(state):
        calls.append(state.get("contract_errors"))
        return DYSLEXIA if len(calls) == 1 else GOOD

    snap = run_to_cause_lock({"agent2": flaky})
    assert snap.next == ("cause_lock",)
    assert len(calls) == 2 and calls[0] is None
    assert any("dyslexia" in e for e in calls[1])               # the retry explained the problem
    assert not snap.values.get("fallbacks")
    assert snap.values["barrier_report"]["confirmed"][0]["factor"] == "transport"
    assert any(a.get("event") == "retry" for a in snap.values["audit"])


def test_agent_that_always_crashes_is_replaced_by_mock_json():
    def crash(state):
        raise ValueError("LLM API is down")

    snap = run_to_cause_lock({"agent2": crash})
    assert snap.next == ("cause_lock",)                          # the demo carries on
    assert snap.values["fallbacks"][0]["agent"] == "agent2"
    assert "fallback" in actors(snap, "agent2")
    assert snap.values["barrier_report"]["confirmed"] == o.agent2({})["barrier_report"]["confirmed"]


def test_forbidden_content_never_reaches_the_state():
    snap = run_to_cause_lock({"agent2": lambda s: DYSLEXIA})
    assert "dyslexia" not in str(snap.values["barrier_report"]).lower()
    assert snap.values["fallbacks"][0]["agent"] == "agent2"


def test_timeout_skips_the_retry_and_falls_back(monkeypatch):
    monkeypatch.setenv("NAJDA_AGENT_TIMEOUT", "0.2")
    calls = []

    def slow(state):
        calls.append(1)
        time.sleep(0.8)
        return GOOD

    started = time.time()
    snap = run_to_cause_lock({"agent2": slow})
    assert snap.next == ("cause_lock",) and len(calls) == 1      # no second attempt
    assert time.time() - started < 0.8                            # did not wait for the slow agent
    assert "timed out" in snap.values["fallbacks"][0]["errors"][0]


def test_strict_mode_raises_instead_of_hiding_the_problem(monkeypatch):
    monkeypatch.setenv("NAJDA_STRICT", "1")
    with pytest.raises(RuntimeError, match="agent2"):
        run_to_cause_lock({"agent2": lambda s: DYSLEXIA})


def test_valid_output_is_cleaned_not_rejected():
    def messy(state):                                            # extra keys, optional fields missing
        return {**GOOD, "audit": ["junk"], "status": "x", "my_debug": 1}

    snap = run_to_cause_lock({"agent2": messy})
    assert snap.values["barrier_report"]["missing_info"] == []   # default filled in
    assert not snap.values.get("fallbacks")
    assert all(isinstance(a, dict) for a in snap.values["audit"])


def test_api_exposes_fallbacks_for_the_dashboard():
    def crash(state):
        raise ValueError("down")

    c = TestClient(create_app(build_graph({"agent2": crash})))
    c.post("/cases", json={"case_id": "F1"})
    c.post("/cases/F1/resume", json={"action": "approve"})
    body = c.post("/cases/F1/resume", json=FULL).json()
    assert body["screen"] == "cause_validation"
    assert body["fallbacks"][0]["agent"] == "agent2"
