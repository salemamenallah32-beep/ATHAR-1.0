"""Exporte les contrats pour l'équipe :
  contracts/openapi.json             spec complète (M6 peut générer un client TS)
  contracts/schemas/*.schema.json    un schéma JSON par sortie d'agent / décision humaine
  contracts/examples/*.json          exemples réels tirés de la base de démo (données synthétiques)

    python -m app.seed && python scripts/export_contracts.py
"""
import json
import sys
import warnings
from pathlib import Path

warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from fastapi.testclient import TestClient  # noqa: E402

from app import schemas  # noqa: E402
from app.main import app  # noqa: E402
from app.seed import as_  # noqa: E402

OUT = ROOT / "contracts"
CONTRACTS = {
    "agent1_situation_report": schemas.SituationReportIn,
    "agent1_questionnaire_draft": schemas.QuestionnaireDraftIn,
    "questionnaire_answers": schemas.QuestionnaireAnswersIn,
    "agent2_cause_analysis": schemas.CauseAnalysisIn,
    "agent3_plan_draft": schemas.PlanDraftIn,
    "agent4_resource_matches": schemas.ResourceMatchesIn,
    "validator_report": schemas.PlanValidationReportIn,
    "agent6_progress_report": schemas.ProgressReportIn,
    "human_lock_decision": schemas.LockDecisionIn,
    "case_create": schemas.CaseCreate,
    "event_create": schemas.EventCreate,
    "student_create": schemas.StudentCreate,
    "agent_context": schemas.AgentContext,
    "auth_login": schemas.LoginIn,
    "auth_token": schemas.TokenOut,
    "consent_update": schemas.ConsentUpdate,
    "admin_user_create": schemas.UserCreate,
    "admin_resource_create": schemas.ResourceCreate,
}


def dump(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")


def main() -> None:
    dump(OUT / "openapi.json", app.openapi())
    for name, model in CONTRACTS.items():
        dump(OUT / "schemas" / f"{name}.schema.json", model.model_json_schema())
    with TestClient(app) as c:
        login = c.post("/auth/login", json={"email": "cm1@athar.demo", "password": "Athar2026!"}).json()
        login["access_token"] = "eyJ...(jeton JWT)"
        dump(OUT / "examples" / "auth_login_response.json", login)
        as_(c, "REV-01")
        for cid in ["CASE-2026-001", "CASE-2026-002", "CASE-2026-003", "CASE-2026-004"]:
            dump(OUT / "examples" / f"case_{cid}.json", c.get(f"/cases/{cid}").json())
        as_(c, "AGENT-1")
        dump(OUT / "examples" / "agent_context_CASE-2026-001.json", c.get("/cases/CASE-2026-001/agent-context").json())
        as_(c, "REV-01")
        dump(OUT / "examples" / "cases_list.json", c.get("/cases").json())
        dump(OUT / "examples" / "students.json", c.get("/students").json())
        dump(OUT / "examples" / "resources.json", c.get("/resources").json())
        as_(c, "CM-01")
        for v in ["summary", "alerts", "trends", "impact"]:
            dump(OUT / "examples" / f"dashboard_{v}.json", c.get(f"/dashboard/{v}").json())
        dump(OUT / "examples" / "audit_CASE-2026-002.json", c.get("/cases/CASE-2026-002/audit").json())
        as_(c, "CM-01")
        dump(OUT / "examples" / "me_cases_CM-01.json", c.get("/me/cases").json())
        as_(c, "T-03")
        dump(OUT / "examples" / "me_classes_T-03.json", c.get("/me/classes").json())
        as_(c, "FAM-0002")
        dump(OUT / "examples" / "me_student_FAM-0002.json", c.get("/me/student").json())
    print("Contrats exportés dans", OUT)


if __name__ == "__main__":
    main()
