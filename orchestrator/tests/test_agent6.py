import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from agent6 import evaluate, parse_criterion  # noqa: E402
from schemas import check  # noqa: E402

PLAN = {"actions": [
    {"id": "A1", "what": "tutoring", "owner": "t", "due": "4w", "success_criteria": "math_score >= 10"},
    {"id": "A2", "what": "transport", "owner": "c", "due": "2w", "success_criteria": "attendance_rate >= 80"}]}
PROFILE = {"history": [], "interventions": [{"id": "A1", "status": "planned"}, {"id": "A2", "status": "planned"}]}


def state(att=62, math=8.5, actions=None, new_signals=None, plan=PLAN):
    return {"baseline_indicators": {"attendance_rate": 62, "math_score": 8.5},
            "plan": plan, "support_profile": PROFILE,
            "followup_data": {"indicators": {"attendance_rate": att, "math_score": math},
                              "actions": actions if actions is not None else [],
                              "new_signals": new_signals or []}}


DONE = [{"id": "A1", "status": "done"}, {"id": "A2", "status": "done"}]


def proposal(**kw):
    return evaluate(state(**kw))["progress_report"]["proposal"]


def test_close_when_criteria_met_and_actions_done():
    assert proposal(att=86, math=11, actions=DONE) == "close"


def test_maintain_when_criteria_met_but_actions_still_open():
    assert proposal(att=86, math=11, actions=[{"id": "A1", "status": "done"},
                                              {"id": "A2", "status": "in_progress"}]) == "maintain"


def test_maintain_on_partial_progress():
    assert proposal(att=70, math=9, actions=[{"id": "A1", "status": "done"}]) == "maintain"


def test_adapt_when_nothing_improves_or_it_gets_worse():
    assert proposal(att=62, math=8.5) == "adapt"
    r = evaluate(state(att=55, math=8))["progress_report"]
    assert r["proposal"] == "adapt" and any("decreased" in a for a in r["alerts"])


def test_adapt_when_an_action_is_blocked_even_with_progress():
    r = evaluate(state(att=70, math=9, actions=[{"id": "A1", "status": "done"},
                                                {"id": "A2", "status": "not_available"}]))["progress_report"]
    assert r["proposal"] == "adapt" and "A2: not available" in r["alerts"]


def test_reassess_on_new_signal_beats_everything():
    assert proposal(att=95, math=15, actions=DONE, new_signals=["bullying report"]) == "reassess"


def test_default_targets_used_when_criteria_are_unusable():
    bad_plan = {"actions": [{"id": "A1", "what": "x", "success_criteria": "be happier"}]}
    r = evaluate(state(att=90, math=12, actions=[{"id": "A1", "status": "done"}], plan=bad_plan))
    assert r["progress_report"]["proposal"] == "close"
    assert r["progress_report"]["criteria_results"][0]["criterion"] == "attendance_rate >= 85"


def test_criteria_parser_never_executes_code():
    assert parse_criterion("math_score >= 10") == ("math_score", ">=", 10.0)
    assert parse_criterion("__import__('os').system('x')") is None
    assert parse_criterion(None) is None


def test_profile_statuses_and_history_are_updated_without_mutating_input():
    s = state(att=86, math=11, actions=DONE)
    out = evaluate(s)["support_profile"]
    assert [i["status"] for i in out["interventions"]] == ["done", "done"]
    assert out["history"][-1]["event"] == "followup_review"
    assert PROFILE["history"] == [] and PROFILE["interventions"][0]["status"] == "planned"


def test_output_satisfies_the_team_contract():
    check("agent6", evaluate(state(att=86, math=11, actions=DONE)))


# ---------- guarded LLM hook ----------
GOOD = "Attendance rose and math improved alongside the planned actions."


def test_good_llm_summary_is_used():
    assert evaluate(state(), llm=lambda p: GOOD)["progress_report"]["summary"] == GOOD


@pytest.mark.parametrize("llm", [
    lambda p: "Math improved because of the tutoring.",      # causal claim
    lambda p: "The student may have dyslexia.",              # diagnosis
    lambda p: "",                                            # empty
    lambda p: 42,                                            # wrong type
    lambda p: (_ for _ in ()).throw(RuntimeError("API down")),  # crash
])
def test_bad_llm_output_falls_back_to_the_template(llm):
    r = evaluate(state(), llm=llm)["progress_report"]["summary"]
    assert "cannot be attributed" in r
