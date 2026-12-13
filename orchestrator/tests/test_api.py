import os
import sys

from fastapi.testclient import TestClient

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from api import create_app  # noqa: E402
from orchestrator import build_graph  # noqa: E402

FULL = {"family": {"transport": "difficult"}, "teacher": {"math": "struggling"},
        "staff": {"tutoring": "none"}}
FOLLOWUP = {"indicators": {"attendance_rate": 70, "math_score": 9},
            "actions": [{"id": "A1", "status": "done"}]}


def new_client(case_id="C1"):
    c = TestClient(create_app(build_graph()))
    r = c.post("/cases", json={"case_id": case_id})
    assert r.status_code == 201
    return c, r.json()


def go(c, body, expect, case_id="C1"):
    r = c.post(f"/cases/{case_id}/resume", json=body)
    assert r.status_code == 200, r.text
    assert r.json()["paused_at"] == expect
    return r.json()


def test_full_flow_over_http():
    c, first = new_client()
    assert first["screen"] == "survey_review"
    assert first["allowed_actions"] == ["approve", "edit", "reject"]
    assert "surveys" in first["payload"]

    go(c, {"action": "approve"}, "wait_responses")
    go(c, FULL, "cause_lock")
    plan = go(c, {"action": "validate"}, "plan_lock")
    assert plan["screen"] == "plan_approval"
    assert plan["payload"]["escalated"] is False
    assert plan["payload"]["plan"]["actions"]

    go(c, {"action": "approve"}, "wait_followup")
    go(c, FOLLOWUP, "followup_lock")
    done = go(c, {"action": "close", "comment": "ok"}, None)
    assert done["screen"] == "closed" and done["status"] == "closed"


def test_invalid_action_is_rejected_and_case_not_broken():
    c, _ = new_client()
    r = c.post("/cases/C1/resume", json={"action": "banana"})
    assert r.status_code == 422
    assert r.json()["detail"]["allowed"] == ["approve", "edit", "reject"]
    assert c.get("/cases/C1").json()["paused_at"] == "survey_lock"   # still paused, still fine


def test_unknown_duplicate_and_finished_cases():
    c, _ = new_client()
    assert c.get("/cases/NOPE").status_code == 404
    assert c.post("/cases", json={"case_id": "C1"}).status_code == 409
    go(c, {"action": "approve"}, "wait_responses")
    go(c, FULL, "cause_lock")
    go(c, {"action": "validate"}, "plan_lock")
    go(c, {"action": "approve"}, "wait_followup")
    go(c, FOLLOWUP, "followup_lock")
    go(c, {"action": "close"}, None)
    assert c.post("/cases/C1/resume", json={"action": "close"}).status_code == 409


def test_audit_and_event_stream():
    c, _ = new_client()
    go(c, {"action": "approve"}, "wait_responses")
    go(c, FULL, "cause_lock")
    go(c, {"action": "validate"}, "plan_lock")
    go(c, {"action": "approve"}, "wait_followup")
    go(c, FOLLOWUP, "followup_lock")
    go(c, {"action": "close"}, None)
    audit = c.get("/cases/C1/audit").json()
    assert audit[0]["node"] == "agent1" and audit[-1]["node"] == "finalize"
    stream = c.get("/cases/C1/events")                     # finished case: replays then closes
    assert stream.headers["content-type"].startswith("text/event-stream")
    assert stream.text.count("data:") == len(audit)


def test_screens_map():
    c = TestClient(create_app(build_graph()))
    body = c.get("/screens").json()
    assert body["screens"]["plan_lock"] == "plan_approval"
    assert body["allowed_actions"]["followup_lock"] == ["adapt", "close", "maintain", "reassess"]


def test_malformed_payloads_are_rejected_without_breaking_the_case():
    c, _ = new_client()
    go(c, {"action": "approve"}, "wait_responses")
    go(c, FULL, "cause_lock")
    go(c, {"action": "validate"}, "plan_lock")
    r = c.post("/cases/C1/resume", json={"action": "modify"})        # modify without a plan
    assert r.status_code == 422 and r.json()["detail"]["error"] == "invalid payload"
    assert c.get("/cases/C1").json()["paused_at"] == "plan_lock"     # still paused, not crashed
    go(c, {"action": "approve"}, "wait_followup")
    bad = {"indicators": {"attendance_rate": 150, "math_score": 11}}
    assert c.post("/cases/C1/resume", json=bad).status_code == 422
    assert c.get("/cases/C1").json()["paused_at"] == "wait_followup"


def test_agents_endpoint_reports_real_vs_stub():
    c = TestClient(create_app(build_graph(), sources={"agent2": "real"}))
    body = c.get("/agents").json()
    assert body["agent2"] == "real" and body["agent3"] == "stub" and body["agent6"] == "real"
