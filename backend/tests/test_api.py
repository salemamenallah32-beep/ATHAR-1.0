"""Le scénario de démo (transport, CASE-2026-001) de bout en bout, puis les garde-fous."""
from datetime import date, timedelta

import pytest
from sqlmodel import Session, select

from app.db import engine
from app.models import AuditLog
from app.seed import as_

CM = {}
CID = "CASE-2026-001"
SRC = [{"kind": "event", "ref_id": "absences:STU-0001"}]
SOON = str(date.today() + timedelta(days=10))


def ok(r, code=None):
    assert r.status_code == (code or r.status_code) and r.status_code < 300, r.text
    return r.json()


def report(**kw):
    base = {"signals": [{"indicator": "absence_rate_mon_fri", "description": "Lundi/vendredi de 5 % à 70 %",
                         "value_before": 0.05, "value_after": 0.7, "support_class": "attendance_access", "sources": SRC}],
            "classes": [{"support_class": "attendance_access", "confidence": 0.84, "justification": "Motif lundi/vendredi"}],
            "needs_investigation": True, "missing_information": ["Trajet domicile-campus"],
            "proposed_priority": "high", "model_version": "agent1-test"}
    return {**base, **kw}


def action(**kw):
    base = {"title": "Abonnement de transport subventionné", "support_class": "attendance_access",
            "owner_role": "support_staff", "owner_name": "SS-01", "due_date": SOON,
            "indicator": "Taux d'absence lundi/vendredi", "target": "< 10 % sur 4 semaines",
            "expected_outcome": "Présence régulière", "factor_ids": []}
    return {**base, **kw}


def run_to_plan(c):
    as_(c, "AGENT-1")
    ok(c.post(f"/cases/{CID}/situation-report", json=report()))
    q = ok(c.post(f"/cases/{CID}/questionnaires", json={
        "respondent_type": "family", "purpose": "Trajet", "model_version": "agent1-test",
        "questions": [{"id": "q1", "text": "Le trajet a-t-il changé récemment ?", "answer_type": "yes_no"},
                      {"id": "q2", "text": "Combien de temps dure le trajet ?", "answer_type": "free_text"}]}))
    as_(c, "CM-01")
    ok(c.post(f"/cases/{CID}/locks/1", json={**CM, "decision": "modify", "target_id": q["id"], "reason": "q2 précisée",
                                             "edits": {"questions": [*q["questions"][:1],
                                                                     {**q["questions"][1], "text": "Durée du trajet aller ?"}]}}))
    as_(c, "CM-01")  # saisie par le case manager pour la famille (sans compte)
    ok(c.post(f"/questionnaires/{q['id']}/answers", json={"respondent_label": "family", "answers": [
        {"question_id": "q1", "value": "oui, déménagement"}, {"question_id": "q2", "value": "1 h 30, 2 bus"}]}))
    as_(c, "AGENT-1")
    f = ok(c.post(f"/cases/{CID}/cause-analysis", json={
        "factors": [{"support_class": "attendance_access", "description": "Trajet de 1 h 30 depuis le déménagement",
                     "status": "confirmed", "confidence": "high", "justification": "Réponse famille",
                     "sources": [{"kind": "questionnaire_answer", "ref_id": f"Q{q['id']}:q2"}]},
                    {"support_class": "social_wellbeing", "description": "Fatigue", "status": "hypothesis",
                     "confidence": "low", "justification": "Observation enseignant", "sources": SRC}],
        "model_version": "agent2-test"}))
    as_(c, "CM-01")
    ok(c.post(f"/cases/{CID}/locks/2", json={**CM, "decision": "approve"}))
    as_(c, "AGENT-1")
    return f["factor_ids"]


def test_demo_journey_end_to_end(client):
    c = client
    f1, f2 = run_to_plan(c)
    assert c.get(f"/cases/{CID}").json()["status"] == "planning"

    # Agent 3, version 1 : une action sans indicateur -> le validateur renvoie à Agent 3
    p1 = ok(c.post(f"/cases/{CID}/plans", json={"objectives": ["Réduire les absences"], "model_version": "agent3-test",
                                                "actions": [action(factor_ids=[f1]),
                                                            action(title="Point hebdo", indicator=None, factor_ids=[f2])]}))
    v1 = ok(c.post(f"/plans/{p1['plan_id']}/validate"))
    assert v1["verdict"] == "needs_revision"
    assert any(ch["rule_id"] == "R3_measurable_indicator" and not ch["passed"] for ch in v1["checks"])

    # version 2 corrigée, ressources de l'Agent 4, validateur OK, verrou 3
    p2 = ok(c.post(f"/cases/{CID}/plans", json={"objectives": ["Réduire les absences"], "model_version": "agent3-test",
                                                "actions": [action(factor_ids=[f1]),
                                                            action(title="Point hebdo", indicator="Points tenus",
                                                                   target="4 sur 4", factor_ids=[f2])]}))
    assert p2["version"] == 2 and p2["correction_loops"] == 1
    rid = next(r["id"] for r in c.get("/resources?support_class=attendance_access").json() if r["type"] == "transport")
    ok(c.post(f"/plans/{p2['plan_id']}/matches", json={"model_version": "agent4-test",
                                                       "matches": [{"action_id": p2["action_ids"][0], "resource_id": rid,
                                                                    "score": 0.9, "justification": "Trajet long"}],
                                                       "unmet_needs": [{"action_id": p2["action_ids"][1], "need": "Navette du soir"}]}))
    v2 = ok(c.post(f"/plans/{p2['plan_id']}/validate"))
    assert v2["verdict"] == "valid" and v2["case_status"] == "plan_pending_approval"
    as_(c, "CM-01")
    lock3 = ok(c.post(f"/cases/{CID}/locks/3", json={**CM, "decision": "approve", "target_id": p2["plan_id"]}))
    assert lock3["new_status"] == "active"

    # suivi Agent 6 puis verrou 4
    as_(c, "SS-01")
    assert len(c.get("/me/actions").json()) == 2
    for aid in p2["action_ids"]:
        ok(c.patch(f"/actions/{aid}", json={"status": "completed"}))
    as_(c, "AGENT-1")
    pr = ok(c.post(f"/cases/{CID}/progress-reports", json={
        "plan_id": p2["plan_id"], "evolution": "progress", "proposal": "propose_closure", "model_version": "agent6-test",
        "actions_completed": 2, "actions_total": 2,
        "indicators": [{"name": "absence_rate_mon_fri", "initial": 0.7, "current": 0.08, "target": "< 10 %"}]}))
    as_(c, "CM-01")
    closed = ok(c.post(f"/cases/{CID}/locks/4", json={**CM, "decision": "close", "target_id": pr["id"],
                                                      "reason": "Absences revenues sous 10 %"}))
    assert closed["new_status"] == "closed"

    detail = c.get(f"/cases/{CID}").json()
    assert [v["lock"] for v in detail["validations"]] == [1, 2, 3, 4]
    assert all(v["reviewer_id"] == "CM-01" for v in detail["validations"])
    assert any(u["need"] == "Navette du soir" for u in c.get("/unmet-needs").json())
    actions = [a["action"] for a in c.get(f"/cases/{CID}/audit").json()]
    assert "agent1.situation_report" in actions and "lock4.close" in actions


def test_only_authorized_humans_can_validate(client):
    as_(client, "AGENT-1")
    q = ok(client.post(f"/cases/{CID}/questionnaires", json={
        "respondent_type": "teacher", "purpose": "x", "model_version": "t",
        "questions": [{"id": "q1", "text": "?", "answer_type": "yes_no"}]}))
    as_(client, "T-03")
    r = client.post(f"/cases/{CID}/locks/1", json={"decision": "approve", "target_id": q["id"]})
    assert r.status_code == 403
    # un agent non plus
    as_(client, "AGENT-1")
    assert client.post(f"/cases/{CID}/locks/1", json={"decision": "approve", "target_id": q["id"]}).status_code == 403
    # on ne répond pas à un questionnaire non approuvé
    as_(client, "CM-01")
    r = client.post(f"/questionnaires/{q['id']}/answers", json={"respondent_label": "t", "answers": []})
    assert r.status_code == 409


def test_wrong_lock_for_status_is_refused(client):
    as_(client, "CM-01")
    r = client.post(f"/cases/{CID}/locks/3", json={**CM, "decision": "approve", "target_id": 1})
    assert r.status_code == 409


def test_reject_needs_a_reason(client):
    as_(client, "CM-02")
    r = client.post("/cases/CASE-2026-003/locks/2", json={**CM, "decision": "reject"})
    assert r.status_code == 422


def test_validator_blocks_diagnosis_words(client):
    f1, _ = run_to_plan(client)
    p = ok(client.post(f"/cases/{CID}/plans", json={
        "objectives": ["Suivi"], "model_version": "t",
        "actions": [action(title="Bilan dyslexie", factor_ids=[f1])]}))
    v = ok(client.post(f"/plans/{p['plan_id']}/validate"))
    assert any(ch["rule_id"] == "R5_no_diagnosis_no_stigma" and not ch["passed"] for ch in v["checks"])


def test_correction_loops_capped_then_human(client):
    f1, _ = run_to_plan(client)
    for _ in range(3):
        p = ok(client.post(f"/cases/{CID}/plans", json={"objectives": ["x"], "model_version": "t",
                                                         "actions": [action(owner_name=None, factor_ids=[f1])]}))
        v = ok(client.post(f"/plans/{p['plan_id']}/validate"))
    assert p["correction_loops"] == 2
    assert v["case_status"] == "plan_pending_approval" and "humain" in v["next"]


def test_urgent_escalation(client):
    as_(client, "T-07")
    r = ok(client.post("/cases", json={"student_id": "STU-0010", "source": "teacher:T-02",
                                       "reason": "L'étudiant dit avoir été frappé sur le trajet"}))
    assert r["urgent"] is True
    as_(client, "CM-01")
    assert r["case_id"] in client.get("/dashboard/alerts").json()["urgent_cases"]


def test_existing_open_case_gets_appended(client):
    as_(client, "T-07")
    r = ok(client.post("/cases", json={"student_id": "STU-0001", "source": "teacher:T-07", "reason": "Encore absent lundi"}))
    assert r == {"case_id": CID, "appended": True, "urgent": False}


def test_consent_blocks_family_survey(client):
    as_(client, "AGENT-1")
    cid = ok(client.post("/cases", json={"student_id": "STU-0005", "source": "x", "reason": "test"}))["case_id"]
    r = client.post(f"/cases/{cid}/questionnaires", json={
        "respondent_type": "family", "purpose": "x", "model_version": "t",
        "questions": [{"id": "q1", "text": "?", "answer_type": "yes_no"}]})
    assert r.status_code == 409


def test_accessibility_needs_authorized_source(client):
    as_(client, "AGENT-1")
    r = ok(client.post(f"/cases/{CID}/situation-report", json=report(
        classes=[{"support_class": "accessibility", "confidence": 0.9, "justification": "devinette"}])))
    assert "accessibility" not in r["support_classes"]


def test_agent_context_has_no_names(client):
    as_(client, "AGENT-1")
    ctx = client.get(f"/cases/{CID}/agent-context").text
    assert "Yasmine" not in ctx and "Ben Salah" not in ctx


def test_identity_requires_role(client):
    as_(client, "T-03")
    assert client.get("/students/STU-0001/identity").status_code == 403
    as_(client, "AGENT-1")
    assert client.get("/students/STU-0001/identity").status_code == 403
    as_(client, "CM-01")
    assert client.get("/students/STU-0001/identity").json()["first_name"] == "Yasmine"


def test_csv_import_rejects_bad_rows(client):
    as_(client, "ADMIN-01")
    csv = ("student_id,date,type,value,subject,text,source\n"
           "STU-0001,2026-12-01,absence,1,,,import_csv\n"
           "STU-9999,2026-12-01,absence,1,,,import_csv\n"
           "STU-0001,pas-une-date,grade,12,Maths,,import_csv\n")
    r = ok(client.post("/intake/csv", files={"file": ("x.csv", csv, "text/csv")}))
    assert r["accepted"] == 1 and len(r["rejected"]) == 2


def test_audit_log_is_append_only(client):
    with Session(engine) as s:
        row = s.exec(select(AuditLog)).first()
        row.action = "tampered"
        s.add(row)
        with pytest.raises(PermissionError):
            s.commit()


def test_dashboard_endpoints(client):
    as_(client, "CM-01")
    s = client.get("/dashboard/summary").json()
    assert s["total_students"] == 30 and s["total_cases"] == 4
    assert client.get("/dashboard/impact").json()["avg_days_signal_to_approved_plan"] == 14.0
    assert all(g.get("hidden") or g["students"] >= 5 for g in client.get("/dashboard/trends?group_by=grade").json()["groups"])


def test_two_questionnaires_then_responses_complete(client):
    as_(client, "AGENT-1")
    ok(client.post(f"/cases/{CID}/situation-report", json=report()))
    qs = [ok(client.post(f"/cases/{CID}/questionnaires", json={
        "respondent_type": r, "purpose": "x", "model_version": "t",
        "questions": [{"id": "q1", "text": "?", "answer_type": "yes_no"}]})) for r in ("family", "teacher")]
    as_(client, "CM-01")
    assert ok(client.post(f"/cases/{CID}/locks/1", json={**CM, "decision": "approve", "target_id": qs[0]["id"]}))["new_status"] == "survey_pending_approval"
    assert ok(client.post(f"/cases/{CID}/locks/1", json={**CM, "decision": "approve", "target_id": qs[1]["id"]}))["new_status"] == "surveys_sent"
    r1 = ok(client.post(f"/questionnaires/{qs[0]['id']}/answers", json={"respondent_label": "family",
                                                                        "answers": [{"question_id": "q1", "dont_know": True}]}))
    assert r1["complete"] and not r1["ready_for_agent2"]
    r2 = ok(client.post(f"/questionnaires/{qs[1]['id']}/answers", json={"respondent_label": "teacher",
                                                                        "answers": [{"question_id": "q1", "value": "non"}]}))
    assert r2["ready_for_agent2"]
    assert client.get(f"/cases/{CID}").json()["status"] == "responses_complete"


# ------------------------------------------------------------------ authentification et droits

def test_login_returns_role_and_home(client):
    client.headers.pop("Authorization", None)
    r = ok(client.post("/auth/login", json={"email": "t03@athar.demo", "password": "Athar2026!"}))
    assert r["role"] == "teacher" and r["home"] == "/me/classes" and r["expires_in"] == 900
    me = ok(client.get("/auth/me", headers={"Authorization": f"Bearer {r['access_token']}"}))
    assert me["id"] == "T-03" and "password_hash" not in me


def test_no_token_is_401(client):
    client.headers.pop("Authorization", None)
    assert client.get("/cases").status_code == 401
    assert client.get("/cases", headers={"Authorization": "Bearer faux"}).status_code == 401


def test_wrong_password_then_lockout(client):
    client.headers.pop("Authorization", None)
    for _ in range(5):
        assert client.post("/auth/login", json={"email": "t07@athar.demo", "password": "non"}).status_code == 401
    r = client.post("/auth/login", json={"email": "t07@athar.demo", "password": "Athar2026!"})
    assert r.status_code == 423
    as_(client, "ADMIN-01")
    ok(client.patch("/admin/users/T-07", json={"unlock": True}))
    client.headers.pop("Authorization", None)
    assert client.post("/auth/login", json={"email": "t07@athar.demo", "password": "Athar2026!"}).status_code == 200


def test_case_manager_sees_only_own_cases(client):
    as_(client, "CM-01")
    ids = {c["id"] for c in client.get("/cases").json()}
    assert "CASE-2026-003" not in ids and "CASE-2026-002" in ids
    assert client.get("/cases/CASE-2026-003").status_code == 403
    as_(client, "REV-01")
    assert client.get("/cases/CASE-2026-003").status_code == 200


def test_teacher_and_leadership_cannot_read_cases(client):
    for who in ("T-03", "DIR-01", "ADMIN-01"):
        as_(client, who)
        assert client.get("/cases/CASE-2026-002").status_code == 403
    as_(client, "DIR-01")
    assert client.get("/dashboard/summary").json()["pending_locks"] == []
    assert client.get("/dashboard/trends").status_code == 200


def test_reviewer_comes_from_token_not_body(client):
    as_(client, "CM-02")
    r = ok(client.post("/cases/CASE-2026-003/locks/2", json={"decision": "approve", "reviewer_id": "CM-99",
                                                             "reviewer_role": "case_manager"}))
    v = client.get("/cases/CASE-2026-003/validations").json()[-1]
    assert r["new_status"] == "planning" and v["reviewer_id"] == "CM-02"


def test_only_action_owner_updates_action(client):
    as_(client, "T-07")
    assert client.patch("/actions/1", json={"status": "completed"}).status_code == 403
    as_(client, "T-03")
    assert client.get("/me/classes").json()["actions"][0]["id"] == 1
    ok(client.patch("/actions/1", json={"status": "completed"}))


def test_family_space_and_consent_withdrawal(client):
    as_(client, "FAM-0002")
    space = ok(client.get("/me/student"))
    assert space["student"]["id"] == "STU-0002" and space["approved_plans"]
    assert "Yasmine" not in str(space)
    assert client.get("/cases/CASE-2026-003").status_code == 403
    # un questionnaire famille en attente, puis retrait du consentement
    as_(client, "AGENT-1")
    q = ok(client.post("/cases/CASE-2026-002/questionnaires", json={
        "respondent_type": "family", "purpose": "suivi", "model_version": "t",
        "questions": [{"id": "q1", "text": "?", "answer_type": "yes_no"}]}))
    as_(client, "FAM-0002")
    r = ok(client.put("/me/consents", json={"consents": {"family_contact": False}}))
    assert q["id"] in r["cancelled_questionnaires"] and r["consents"]["family_contact"] is False


def test_family_answers_own_questionnaire_only(client):
    as_(client, "FAM-0002")
    assert client.get("/me/questionnaires").json() == []
    as_(client, "FAM-0003")
    # le questionnaire du cas 3 est déjà répondu ; aucun en attente
    assert client.get("/me/questionnaires").json() == []


def test_admin_manages_users_and_resources(client):
    as_(client, "ADMIN-01")
    ok(client.post("/admin/users", json={"id": "T-20", "email": "T20@athar.demo", "display_name": "Prof",
                                         "role": "teacher", "password": "motdepasse20"}), 201)
    assert client.post("/admin/users", json={"id": "FAM-9", "email": "f9@athar.demo", "display_name": "F",
                                             "role": "family", "password": "motdepasse20"}).status_code == 422
    r = ok(client.post("/admin/resources", json={"name": "Bus de nuit", "type": "transport",
                                                 "support_classes": ["attendance_access"], "eligibility": "Tous",
                                                 "last_verified": str(date.today())}), 201)
    ok(client.patch(f"/admin/resources/{r['id']}", json={"available": False}))
    client.headers.pop("Authorization", None)
    assert client.post("/auth/login", json={"email": "t20@athar.demo", "password": "motdepasse20"}).status_code == 200
    as_(client, "CM-01")
    assert client.get("/admin/users").status_code == 403


def test_passwords_are_hashed(client):
    from app.models import User
    with Session(engine) as s:
        u = s.get(User, "CM-01")
        assert u.password_hash.startswith("$2") and "Athar2026!" not in u.password_hash
