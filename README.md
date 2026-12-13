# ATHAR / NAJDA AI – inclusive school support platform

One monorepo merging the three original archives (`ATHAR-main`, `ATHAR-feature-orchestrator`, `athar-frontend`):

```
ATHAR/
├── frontend/        React 19 + Vite web app (staff · parent · admin portals, FR/AR) + new "Workflow IA" and ML screens
├── backend/         Platform API – FastAPI + SQLModel: auth, cases, 4 human locks, validator, audit, dashboards, /ml
├── ml/              NAJDA ML/DL: stage 1 XGBoost + stage 2 PyTorch MLP + SHAP, trained artifacts, notification agent
├── orchestrator/    LangGraph multi-agent workflow (Agents 1-4, validator, Agent 6) with human-in-the-loop interrupts
│   └── agents/      the real agents plugged into the graph (agent1 … validator)
├── agents/
│   ├── agent3_support_planner/   Gemini planner + deterministic fallback
│   ├── agent4_expert_matcher/    explainable weighted resource matching
│   └── agent2_plan_drafter/      optional LangGraph + Gemini plan drafter for the platform API
├── docs/ARCHITECTURE.md          final architecture (diagrams, components, guard-rails)
├── scripts/                      install.sh · dev.sh · test_all.sh · e2e_demo.py
└── docker-compose.yml
```

## Quick start

**Docker**
```bash
cp .env.example .env          # set ATHAR_JWT_SECRET; GEMINI_API_KEY is optional
docker compose up --build
```
Web app http://localhost:5173 · API docs http://localhost:8000/docs · orchestrator docs http://localhost:8001/docs

**Without Docker** (Python 3.11+, Node 20+, preferably in a virtualenv)
```bash
./scripts/install.sh
./scripts/dev.sh
```

Log in as **`cm1@athar.demo` / `Athar2026!`** (case manager), then:
1. **Cas → CASE-2026-001 → "Lancer le dépistage"**: the ML/DL cascade screens the student from their real events.
2. **"Lancer dans le workflow IA"** (or the *Workflow IA* menu): the agents run; you decide at each of the 4 locks.

## Tests

```bash
./scripts/test_all.sh
```
227 tests: ML 8 · backend 29 · Agents 3/4 7 (+1 live-Gemini test skipped without a key) · Agent 2 drafter 20 ·
orchestrator 74 + contract check of the 5 real agents · frontend 89 (+ typecheck).

## What changed in the merge

* Duplicates removed: `athar-backend` and `agent3_support_planner` were identical in two archives.
* **ML wired into the platform**: `ml/najda/service.py` (single inference service, features derived from platform events) and backend `/ml` endpoints (role-checked, consent-checked, audited).
* **Real agents in the LangGraph orchestrator** instead of stubs: ML-backed Agent 1, rule (+ optional Gemini) Agent 2, Agent 3 planner (Gemini or rules), Agent 4 matcher on a validated catalogue, a 5-rule validator. Agent 6 was already real.
* Orchestrator API: `student_id` / `features` on case creation, case listing, auth with the platform's JWT.
* Agents 3 and 4 turned into importable packages (their `schemas.py` clashed); Agent 3 no longer crashes at import without an API key.
* Frontend: orchestrator + ML clients, "Workflow IA" pages, ML screening card in the case file, FR/AR strings, tests.
* Fixed: `ml/run_agent.py` only loaded the model for the default dataset; Agent 2 drafter's Dockerfile copied a non-existent folder.
* Docker images for every service, compose file, env template, scripts.

See **[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)** for the full architecture and the known limits.
Synthetic data only. Model outputs are vigilance signals for school professionals, never diagnoses.
