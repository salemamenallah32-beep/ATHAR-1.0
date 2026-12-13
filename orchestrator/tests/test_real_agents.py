"""End-to-end run with the REAL agents (ML Agent 1, rule/LLM Agents 2-3, matcher Agent 4, validator)."""
import os
import sys

import pytest
from fastapi.testclient import TestClient
from langgraph.types import Command

pytest.importorskip("torch")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ["ATHAR_DISABLE_LLM"] = "1"                     # deterministic in CI
os.environ.pop("ATHAR_API_URL", None)

from api import create_app  # noqa: E402
from orchestrator import build_graph  # noqa: E402
from registry import load_real  # noqa: E402

ANSWERS = {"family": {"trip": "the bus takes 1h30 since we moved, he is often late"},
           "teacher": {"math": "struggling with fractions"},
           "staff": {"tutoring": "none"}}


@pytest.fixture(scope="module")
def real():
    overrides, sources = load_real(forced=set())
    assert {k for k, v in sources.items() if v == "real"} >= {"agent1", "agent2", "agent3", "agent4", "validator"}
    return overrides, sources


def test_full_workflow_with_real_agents(real):
    g = build_graph(real[0])
    cfg = {"configurable": {"thread_id": "E2E"}, "recursion_limit": 60}
    g.invoke({"case_id": "E2E", "student_id": "STU-00007"}, cfg)
    s = g.get_state(cfg)
    assert s.next == ("survey_lock",)
    sr = s.values["situation_report"]
    assert sr["signal_detected"] and sr["ml"]["data_source"] == "najda_dataset"
    assert {sv["to"] for sv in s.values["surveys"]} == {"family", "teacher", "staff"}

    g.invoke(Command(resume={"action": "approve"}), cfg)
    g.invoke(Command(resume=ANSWERS), cfg)
    s = g.get_state(cfg)
    assert s.next == ("cause_lock",)
    factors = {c["factor"] for c in s.values["barrier_report"]["confirmed"]}
    assert {"transport", "pedagogical"} <= factors

    g.invoke(Command(resume={"action": "validate"}), cfg)
    s = g.get_state(cfg)
    assert s.next == ("plan_lock",)
    assert s.values["validation"]["passed"], s.values["validation"]
    assert s.values["plan"]["source"] == "rules"
    assert s.values["matches"] and all(m["resource_id"].startswith("RES-") for m in s.values["matches"])
    assert not s.values.get("fallbacks")

    g.invoke(Command(resume={"action": "approve"}), cfg)
    acts = [{"id": a["id"], "status": "done"} for a in s.values["plan"]["actions"]]
    g.invoke(Command(resume={"indicators": {"attendance_rate": 95, "math_score": 12.5}, "actions": acts}), cfg)
    s = g.get_state(cfg)
    assert s.next == ("followup_lock",)
    assert s.values["progress_report"]["proposal"] == "close"
    g.invoke(Command(resume={"action": "close", "comment": "targets reached"}), cfg)
    assert g.get_state(cfg).values["status"] == "closed"


def test_api_with_auth(real):
    import jwt
    secret = "test-secret-0123456789-0123456789-xx"
    app = create_app(build_graph(real[0]), real[1], auth_secret=secret)
    c = TestClient(app)
    assert c.post("/cases", json={"case_id": "A1"}).status_code == 401
    fam = jwt.encode({"sub": "FAM", "role": "family"}, secret, algorithm="HS256")
    assert c.post("/cases", json={"case_id": "A1"}, headers={"Authorization": f"Bearer {fam}"}).status_code == 403
    cm = {"Authorization": "Bearer " + jwt.encode({"sub": "CM-01", "role": "case_manager"}, secret, algorithm="HS256")}
    r = c.post("/cases", json={"case_id": "A1", "student_id": "STU-00020"}, headers=cm)
    assert r.status_code == 201 and r.json()["screen"] == "survey_review"
    assert c.get("/cases", headers=cm).json()[0]["student_id"] == "STU-00020"
