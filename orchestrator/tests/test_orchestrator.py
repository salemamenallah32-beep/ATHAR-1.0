import os
import sys

import pytest
from langgraph.types import Command

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from orchestrator import build_graph  # noqa: E402

FULL = {"family": {"transport": "difficult"}, "teacher": {"math": "struggling"},
        "staff": {"tutoring": "none"}}
FOLLOWUP = {"indicators": {"attendance_rate": 70, "math_score": 9},
            "actions": [{"id": "A1", "status": "done"}]}


class Case:
    """Drives one case through the graph and reports where it is paused."""
    def __init__(self, overrides=None, case_id="T"):
        self.g = build_graph(overrides)
        self.cfg = {"configurable": {"thread_id": case_id}, "recursion_limit": 50}
        self.g.invoke({"case_id": case_id}, self.cfg)

    @property
    def at(self):
        n = self.g.get_state(self.cfg).next
        return n[0] if n else None

    @property
    def s(self):
        return self.g.get_state(self.cfg).values

    def resume(self, value):
        self.g.invoke(Command(resume=value), self.cfg)
        return self.at

    def payload(self):                                     # what the paused screen would receive
        return self.g.get_state(self.cfg).tasks[0].interrupts[0].value


def to_plan_lock(c):
    assert c.at == "survey_lock"
    assert c.resume({"action": "approve"}) == "wait_responses"
    assert c.resume(FULL) == "cause_lock"
    assert c.resume({"action": "validate"}) == "plan_lock"


def to_followup_lock(c):
    to_plan_lock(c)
    assert c.resume({"action": "approve"}) == "wait_followup"
    assert c.resume(FOLLOWUP) == "followup_lock"


# ---------- happy path and early exit ----------
def test_happy_path():
    c = Case()
    to_followup_lock(c)
    assert c.s["progress_report"]["proposal"] == "maintain"
    assert c.resume({"action": "close", "comment": "done"}) is None
    assert c.s["status"] == "closed"


def test_no_signal_ends_immediately():
    def agent1(state):
        return {"situation_report": {"signal_detected": False}}
    assert Case({"agent1": agent1}).at is None


# ---------- Lock 1 and the survey loops ----------
def test_survey_reject_reruns_agent1():
    c = Case()
    assert c.resume({"action": "reject", "comment": "too long"}) == "survey_lock"
    assert [a["node"] for a in c.s["audit"]].count("agent1") == 2


def test_survey_edit_replaces_surveys():
    c = Case()
    new = [{"to": "family", "questions": ["Q?"]}]
    assert c.resume({"action": "edit", "surveys": new}) == "survey_lock"
    assert c.s["surveys"] == new


def test_reminders_capped_at_2_and_answers_kept():
    c = Case()
    c.resume({"action": "approve"})
    assert c.resume({"family": {"transport": "difficult"}}) == "wait_responses"
    assert c.resume({"ping": True}) == "wait_responses"
    assert c.resume({"ping": True}) == "cause_lock"        # moves on with gaps
    assert c.s["reminders"] == 2
    assert c.s["survey_responses"]["family"] == {"transport": "difficult"}


# ---------- Agent 2 investigation cap ----------
def test_investigation_capped_at_2_rounds():
    def agent2(state):
        return {"barrier_report": {"confirmed": [], "hypotheses": [], "unknown": [],
                                   "missing_info": ["transport"], "schema_ok": True}}
    c = Case({"agent2": agent2})
    for _ in range(2):
        c.resume({"action": "approve"})
        assert c.resume(FULL) == "survey_lock"             # sent back for new questions
    c.resume({"action": "approve"})
    assert c.resume(FULL) == "cause_lock"
    assert c.s["investigation_rounds"] == 2


# ---------- Validator cap and escalation ----------
def bad_agent3(state):
    return {"plan": {"actions": [{"id": "A1", "what": "x", "due": "1w",
                                  "success_criteria": "y"}]}}  # no owner


def test_validator_cap_escalates_to_human():
    c = Case({"agent3": bad_agent3})
    c.resume({"action": "approve"})
    c.resume(FULL)
    assert c.resume({"action": "validate"}) == "plan_lock"
    assert c.s["validator_runs"] == 3
    assert c.s["validation"]["passed"] is False
    assert c.payload()["escalated"] is True
    c.resume({"action": "approve", "comment": "accepted by counselor"})
    entry = [a for a in c.s["audit"] if a["node"] == "lock3_plan"][-1]
    assert entry["escalated"] and entry["override_reason"]


# ---------- Lock 3 ----------
def test_plan_reject_gives_fresh_budget():
    c = Case()
    to_plan_lock(c)
    assert c.resume({"action": "reject", "comment": "needs tutoring first"}) == "plan_lock"
    assert c.s["validator_runs"] == 1


def test_plan_modify_is_revalidated():
    c = Case()
    to_plan_lock(c)
    edited = {"actions": [{"id": "A9", "what": "Edited", "owner": "teacher",
                           "due": "2w", "success_criteria": "z"}]}
    assert c.resume({"action": "modify", "plan": edited}) == "plan_lock"
    assert c.s["plan"] == edited


# ---------- Lock 4 ----------
@pytest.mark.parametrize("action,expected",
                         [("maintain", "wait_followup"), ("adapt", "plan_lock"),
                          ("reassess", "survey_lock")])
def test_followup_decisions(action, expected):
    c = Case()
    to_followup_lock(c)
    assert c.resume({"action": action}) == expected


# ---------- audit ----------
def test_audit_is_append_only():
    c = Case()
    n1 = len(c.s["audit"])
    c.resume({"action": "approve"})
    assert len(c.s["audit"]) > n1
    assert c.s["audit"][0]["node"] == "agent1"
