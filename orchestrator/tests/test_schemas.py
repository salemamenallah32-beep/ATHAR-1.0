import os
import sys

import pytest
from pydantic import ValidationError

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import orchestrator as o  # noqa: E402
from schemas import INPUT_MODELS, OUTPUT_MODELS, check, check_input  # noqa: E402

FULL = {"family": {"transport": "difficult"}, "teacher": {"math": "struggling"},
        "staff": {"tutoring": "none"}}
FOLLOWUP = {"indicators": {"attendance_rate": 86, "math_score": 11},
            "actions": [{"id": "A1", "status": "done"}]}


def test_stub_agents_satisfy_the_contract():
    check("agent1", o.agent1({}))
    check("agent2", o.agent2({}))
    plan = check("agent3", o.agent3({}))
    check("agent4", o.agent4({}))
    check("validator", o.validator({"plan": plan["plan"]}))
    state = {"baseline_indicators": {"attendance_rate": 62, "math_score": 8.5},
             "followup_data": FOLLOWUP}
    check("agent6", o.agent6(state))


def test_demo_payloads_satisfy_the_input_contract():
    check_input("survey_lock", {"action": "approve"})
    check_input("wait_responses", FULL)
    check_input("cause_lock", {"action": "validate"})
    check_input("plan_lock", {"action": "approve"})
    check_input("wait_followup", FOLLOWUP)
    check_input("followup_lock", {"action": "close", "comment": "ok"})


def test_orchestrator_keys_and_extra_fields_are_tolerated():
    out = o.agent1({})                                    # contains audit + status, not in the contract
    assert "audit" not in check("agent1", out)
    out["situation_report"]["signals"][0]["confidence_note"] = "extra field"
    clean = check("agent1", out)
    assert clean["situation_report"]["signals"][0]["confidence_note"] == "extra field"


def test_hypothesis_defaults_to_unconfirmed_and_cannot_be_confirmed():
    ok = check("agent2", {"barrier_report": {"hypotheses": [{"factor": "transport", "reason": "late arrivals"}]}})
    assert ok["barrier_report"]["hypotheses"][0]["status"] == "unconfirmed"
    with pytest.raises(ValidationError):
        check("agent2", {"barrier_report": {"hypotheses": [
            {"factor": "transport", "reason": "x", "status": "confirmed"}]}})


@pytest.mark.parametrize("agent,bad", [
    ("agent2", {"barrier_report": {"hypotheses": [{"factor": "pedagogical", "reason": "possible dyslexia"}]}}),
    ("agent2", {"barrier_report": {"confirmed": [{"factor": "poverty", "source": "family_survey"}]}}),
    ("agent1", {"situation_report": {"signal_detected": True}, "surveys": [{"to": "family", "questions": ["q?"]}]}),
    ("agent1", {"situation_report": {"signal_detected": True, "indicators": {"attendance_rate": 62, "math_score": 8}}}),
    ("agent1", {"situation_report": {"signal_detected": True, "indicators": {"attendance_rate": 62, "math_score": 8}},
                "surveys": [{"to": "child", "questions": ["q?"]}]}),
    ("agent1", {"situation_report": {"signal_detected": True, "indicators": {"attendance_rate": 62, "math_score": 8}},
                "surveys": [{"to": "family", "questions": ["Does he have autism?"]}]}),
    ("agent3", {"plan": {"actions": []}}),
    ("agent3", {"plan": {"actions": [{"id": "A1", "what": "Treat the learning disorder"}]}}),
    ("agent4", {"matches": [], "unmet_needs": []}),
    ("validator", {"validation": {"passed": False, "issues": []}}),
    ("agent6", {"progress_report": {"attendance_change": 5, "math_change": 1, "actions_done": "1/1",
                                    "proposal": "close", "summary": "Better because of the tutoring."}}),
    ("agent6", {"progress_report": {"attendance_change": 5, "math_change": 1, "actions_done": "1/1",
                                    "proposal": "close_now", "summary": "Fine."}}),
])
def test_invalid_outputs_are_rejected(agent, bad):
    with pytest.raises(ValidationError):
        check(agent, bad)


@pytest.mark.parametrize("node,bad", [
    ("survey_lock", {"action": "edit"}),
    ("plan_lock", {"action": "modify"}),
    ("cause_lock", {"action": "correct"}),
    ("wait_followup", {"indicators": {"attendance_rate": 150, "math_score": 11}}),
    ("followup_lock", {"action": "archive"}),
])
def test_invalid_human_inputs_are_rejected(node, bad):
    with pytest.raises(ValidationError):
        check_input(node, bad)


def test_reminder_ping_is_a_valid_empty_response():
    assert check_input("wait_responses", {"ping": True}) == {}


def test_json_schema_export_works_for_every_model():
    for m in list(OUTPUT_MODELS.values()) + list(INPUT_MODELS.values()):
        assert m.model_json_schema()
