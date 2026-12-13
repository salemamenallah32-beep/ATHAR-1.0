"""Live end-to-end demo: platform API (8000) + orchestrator (8001) must be running (scripts/dev.sh).
Runs CASE-2026-001 (transport scenario) through ML screening, the 5 agents, the 4 human locks and Agent 6."""
import httpx, json, sys
B, O = "http://127.0.0.1:8000", "http://127.0.0.1:8001"
tok = httpx.post(f"{B}/auth/login", json={"email": "cm1@athar.demo", "password": "Athar2026!"}).json()["access_token"]
H = {"Authorization": f"Bearer {tok}"}
c = httpx.Client(timeout=120, headers=H)
print("no token ->", httpx.post(f"{O}/cases", json={"case_id": "X"}).status_code)
print("agents:", c.get(f"{O}/agents").json())
ml = c.get(f"{B}/ml/students/STU-0001/screen").json()
print("backend ML STU-0001:", ml["abnormal"], ml["flagged_categories"], ml["indicators"])
v = c.post(f"{O}/cases", json={"case_id": "CASE-2026-001-AI", "student_id": "STU-0001"}).json()
sr = v["state"]["situation_report"]
print("1)", v["screen"], "| source:", sr["ml"]["data_source"], "| cats:", sr["categories"])
v = c.post(f"{O}/cases/CASE-2026-001-AI/resume", json={"action": "approve"}).json(); print("2)", v["screen"])
ans = {"family": {"Q1 How does the student usually get to school": "Two buses since we moved to Ariana, he is often late on Mondays"},
       "teacher": {"Q1 In which subject": "Struggling in mathematics, fractions"},
       "staff": {"Q1 Is any tutoring already assigned?": "none"}}
v = c.post(f"{O}/cases/CASE-2026-001-AI/resume", json=ans).json()
print("3)", v["screen"], [x["factor"] for x in v["state"]["barrier_report"]["confirmed"]])
v = c.post(f"{O}/cases/CASE-2026-001-AI/resume", json={"action": "validate"}).json()
s = v["state"]
print("4)", v["screen"], "validation:", s["validation"], "| plan source:", s["plan"]["source"])
for a in s["plan"]["actions"]: print("    ", a["id"], a["what"], "->", a["success_criteria"])
for m in s["matches"]: print("     match", m["resource_id"], m["name"])
v = c.post(f"{O}/cases/CASE-2026-001-AI/resume", json={"action": "approve"}).json(); print("5)", v["screen"])
acts = [{"id": a["id"], "status": "done"} for a in s["plan"]["actions"]]
v = c.post(f"{O}/cases/CASE-2026-001-AI/resume", json={"indicators": {"attendance_rate": 92, "math_score": 11}, "actions": acts}).json()
print("6)", v["screen"], "agent6:", v["state"]["progress_report"]["proposal"], "|", v["state"]["progress_report"]["summary"])
v = c.post(f"{O}/cases/CASE-2026-001-AI/resume", json={"action": "close", "comment": "objectives met"}).json()
print("7)", v["screen"], v["status"], "| audit entries:", len(v["state"]["audit"]), "| fallbacks:", v["fallbacks"])
print("list:", c.get(f"{O}/cases").json())
