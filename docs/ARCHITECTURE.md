# ATHAR / NAJDA – Final architecture

ATHAR detects students who may need support, finds out why, and builds a support plan with the school team.
**Machine learning flags, agents propose, humans decide.** Every output is a vigilance signal, never a diagnosis.
All data in this repository is **synthetic**.

## 1. Big picture

```mermaid
flowchart LR
  subgraph Browser
    FE["Web app – React 19 + Vite + Tailwind<br/>FR / AR (RTL)<br/>portals: staff · parent · admin"]
  end

  subgraph API["Platform API – FastAPI :8000 (backend/)"]
    AUTH["/auth – JWT + bcrypt, 10 roles"]
    CASES["/cases /locks /plans /actions<br/>4 human locks, validator R1–R7"]
    MLAPI["/ml – screening endpoints"]
    DASH["/dashboard /me /admin"]
    DB[("SQLite / SQLModel<br/>append-only audit")]
  end

  subgraph ORCH["Orchestrator – LangGraph :8001 (orchestrator/)"]
    G["StateGraph + MemorySaver<br/>interrupts = human locks<br/>safe runner: timeout · contract · retry · fallback"]
    A1["Agent 1 – detection + surveys"]
    A2["Agent 2 – barrier analysis"]
    A3["Agent 3 – support planner"]
    A4["Agent 4 – resource matcher"]
    V["Validator R1–R5"]
    A6["Agent 6 – follow-up"]
  end

  subgraph MLPKG["ML / DL – NAJDA (ml/)"]
    S1["Stage 1 – XGBoost (calibrated, recall-oriented)"]
    S2["Stage 2 – PyTorch MLP multi-label"]
    SH["SHAP explanations"]
    NA["Notification agent + human outbox"]
  end

  LLM[("Gemini (optional)")]

  FE -- "login, cases, locks, ML" --> API
  FE -- "same JWT: start / resume runs" --> ORCH
  MLAPI --> MLPKG
  A1 -- "agent account: /ml/students/{id}/screen" --> MLAPI
  A1 -. "dataset / features" .-> MLPKG
  G --> A1 & A2 & A3 & A4 & V & A6
  A2 -.-> LLM
  A3 -.-> LLM
  AUTH --- DB
  CASES --- DB
```

| Component | Folder | Tech | Port |
|---|---|---|---|
| Web app | `frontend/` | React 19, TypeScript, Vite 8, Tailwind 4, i18next (FR/AR), Vitest | 5173 |
| Platform API | `backend/` | FastAPI, SQLModel (SQLite → PostgreSQL via `ATHAR_DATABASE_URL`), PyJWT, bcrypt | 8000 |
| ML / DL | `ml/` | scikit-learn, XGBoost, PyTorch, SHAP (package `najda`) | – (library) |
| Orchestrator | `orchestrator/` | LangGraph 1.x, FastAPI, Pydantic contracts, SSE | 8001 |
| Agent 3 / Agent 4 | `agents/agent3_support_planner`, `agents/agent4_expert_matcher` | Pydantic, google-genai (optional) | – (library) |
| Agent 2 plan drafter (optional) | `agents/agent2_plan_drafter` | LangGraph + LangChain + Gemini, works on the platform API | 8002 |

## 2. ML / DL layer (`ml/`)

```
student (33 features: attendance, grades, teacher observations, keyword flags)
   │
   ▼ STAGE 1 – machine learning: XGBoost binary, sigmoid-calibrated, F2 threshold (favours recall)
 normal ───────────► nothing
   │ needs attention
   ▼ STAGE 2 – deep learning: PyTorch MLP (64-32, dropout 0.35, BCE with pos_weight), trained on flagged students
 learning difficulties │ wellbeing │ social situation / access to school   (multi-label, per-class thresholds)
   │
   ▼ SHAP (TreeExplainer on stage-2 XGBoost twins) → top factors per flagged class
```

* Split **by school** (no leakage), calibration + thresholds learnt on validation, comparison models (LogReg, XGBoost) reported in `ml/outputs/report.md`.
* `najda/service.py` is the single inference entry point (loaded once, thread-safe):
  `screen(rows)` for feature rows, `screen_events(events)` which **derives the features from raw platform events**
  (absences, grades, observations → absence rates, slopes, Monday/Friday share, grade trends, keyword flags FR/EN/AR).
  Missing features are imputed with the training medians.
* Public class names avoid diagnostic wording (`learning_difficulties`, `wellbeing`, `social_access`) and map to
  the platform's support classes and the orchestrator's categories.
* `agent/` (notification agent): drafts messages for parents / teacher / direction / specialist into an outbox that
  **waits for human approval**; specialist messages need parental consent; a linter blocks diagnoses, scores and names.

## 3. Platform API (`backend/`)

The system of record: pseudonymised students (`STU-0001`, identity in a separate table readable only by a case manager / admin),
cases, agent outputs, the 4 human locks, deterministic plan validator (R1–R7), dashboards with k-anonymity (groups < 5 hidden),
urgent-risk escalation, consent checks, append-only audit log. Contracts: `backend/CONTRACTS.md`, `backend/contracts/`.

**New in the merge – `/ml`:**

| Endpoint | Roles | What |
|---|---|---|
| `GET /ml/info` | case manager, reviewer, agent, admin, leadership | model version, thresholds, features |
| `POST /ml/screen` | case manager, reviewer, agent | batch screening of feature rows (≤ 500) |
| `GET /ml/students/{id}/screen` | case manager, reviewer, agent | builds features from the student's events, screens, **audits** the call; refused without `academic_records` consent |
| `GET /ml/demo?n=` | case manager, reviewer, agent | held-out test-school students |

If torch/xgboost are not installed, the API still starts and `/ml` answers 503.

## 4. Agentic layer – orchestrator (`orchestrator/`)

```mermaid
flowchart TD
  S([open case]) --> A1[Agent 1<br/>ML screening + neutral surveys]
  A1 -->|no signal| E([end])
  A1 --> SC[survey check] --> L1{{LOCK 1<br/>surveys}}
  L1 -->|edit| SC
  L1 -->|reject| A1
  L1 -->|approve| D[dispatch] --> W[/wait for answers/]
  W -->|incomplete, ≤2 reminders| R[remind] --> W
  W --> A2[Agent 2<br/>barrier analysis]
  A2 -->|missing info, ≤2 rounds| M[more questions] --> A1
  A2 --> L2{{LOCK 2<br/>causes}}
  L2 -->|request more| M
  L2 -->|validate / correct| A3[Agent 3<br/>support planner]
  A3 --> A4[Agent 4<br/>resource matcher] --> V[Validator]
  V -->|fail, ≤3 runs| A3
  V --> L3{{LOCK 3<br/>plan}}
  L3 -->|modify| V
  L3 -->|reject| A3
  L3 -->|approve| ACT[activate plan] --> WF[/wait follow-up data/]
  WF --> A6[Agent 6<br/>progress evaluation] --> L4{{LOCK 4<br/>follow-up}}
  L4 -->|maintain| WF
  L4 -->|adapt| A3
  L4 -->|reassess| A1
  L4 -->|close| F([closed])
```

Every agent call goes through `safe.py`: timeout (`NAJDA_AGENT_TIMEOUT`), Pydantic contract check (`schemas.py`),
one retry with the errors fed back (`state["contract_errors"]`), then a flagged mock fallback (shown in the UI).
Loops are capped, every node writes to an append-only audit list, nothing closes without Lock 4.

| Agent | File | How it works | LLM |
|---|---|---|---|
| Agent 1 – detection | `agents/agent1.py` | NAJDA cascade. Data source, first that works: features sent with the case → platform API `/ml/students/{id}/screen` (agent service account) → synthetic dataset (`STU-00042`) → demo student. Drafts neutral family/teacher/staff surveys per flagged category, adds Agent 2's missing-info questions on re-runs. | – |
| Agent 2 – barriers | `agents/agent2.py` | Keyword rules confirm factors **only from respondents' answers**; unconfirmed ML categories become `unconfirmed` hypotheses; "I don't know" → unknown; confidence from agreement between sources. | optional extra hypotheses, re-checked (allowed factor, neutral wording, always unconfirmed) |
| Agent 3 – planner | `agents/agent3.py` → `agents/agent3_support_planner` | Builds `SupportPlannerInput` (factors, needs, validator issues + reviewer comment + follow-up alerts as constraints). Gemini structured output when `GEMINI_API_KEY` is set, otherwise a deterministic rule planner. Converts to measurable actions (`attendance_rate >= 85`, `math_score >= 10`). | optional (Gemini 2.5 Flash) |
| Agent 4 – resources | `agents/agent4.py` → `agents/agent4_expert_matcher` | Weighted, explainable matching (domain 0.30, qualification 0.25, location, governorate, language, modality, availability, age) on the **validated catalogue** only; no candidate ≥ 0.5 → `unmet_needs`. | – |
| Validator | `agents/validator.py` | R1 owner/due/criterion · R2 measurable criterion · R3 no diagnostic wording · R4 every confirmed barrier covered · R5 no invented resource. | – |
| Agent 6 – follow-up | `agent6.py` | Deltas vs. baseline, action completion, plan criteria → proposes maintain / adapt / reassess / close; summary never claims causation. | optional polish, guarded |

**API** (`api.py`): `POST /cases {case_id, student_id?, features?}`, `GET /cases`, `GET /cases/{id}` (screen to show + allowed actions + payload),
`POST /cases/{id}/resume`, `GET /cases/{id}/audit`, `GET /cases/{id}/events` (SSE), `GET /agents`.
With `ORCH_REQUIRE_AUTH=1` it verifies the **platform API's JWT** (shared `ATHAR_JWT_SECRET`) and accepts only
`case_manager`, `authorized_reviewer` and `agent`.

## 5. Web app (`frontend/`)

Login against the platform API; the **backend decides the role** and the portal (staff, parent, admin). Token in memory only.

* Staff portal (case manager / reviewer): case queue, case file with the 4 locks (platform API), **ML / DL screening card**
  (probabilities per class, SHAP factors, indicators, model version, "not a diagnosis" note), **"Workflow IA"** page:
  start a run, see each step, answer the lock (comment required for reject / more info / adapt / reassess / close / escalated approval),
  enter survey answers and follow-up data, read the barrier report, plan, matched resources, validator result, Agent 6 report, audit trail.
* Teacher / support staff: own actions and questionnaires. Parent: child dashboard, consents. Admin: accounts, resources, impact.

## 6. Security and responsible-AI guard-rails

* Pseudonymous ids only for agents and the model; names live in a separate table (case manager / admin).
* JWT (15 min humans, 12 h agent account), role + per-case access checks, 5 failed logins → 15 min lock, security headers.
* Consent checked before surveys and before ML screening of a platform student.
* No diagnosis anywhere: forbidden-term checks in contracts, validator, Agent 2, Agent 3, notification linter.
* Hypotheses can never be "confirmed" by a model; only respondents confirm barriers.
* Four human locks; nothing is sent or closed automatically; append-only audit in both services.
* LLM is optional and always behind deterministic re-validation with a rule-based fallback.

## 7. Run, test, deploy

| | Command |
|---|---|
| Docker (all services) | `cp .env.example .env && docker compose up --build` → http://localhost:5173 |
| Local, no Docker | `./scripts/install.sh` once, then `./scripts/dev.sh` |
| All tests | `./scripts/test_all.sh` (ML 8 · backend 29 · agents 3/4 7 · agent2 drafter 20 · orchestrator 74 + contract check · frontend 89) |
| Live end-to-end demo | `python scripts/e2e_demo.py` while `dev.sh` runs |
| Retrain the model | `cd ml && python train.py` (≈15 s on CPU) |

Demo login: `cm1@athar.demo` / `Athar2026!` (other roles in `backend/README.md`).

## 8. Known limits

* Synthetic data: metrics validate the pipeline, not real-world performance. The model was trained on ages 7–15 features;
  platform events are mapped to those features approximately.
* The orchestrator keeps runs in memory (`MemorySaver`): a restart loses in-flight runs. Production: LangGraph SQLite/Postgres checkpointer.
* The orchestrator workflow and the platform API's case workflow are linked through Agent 1 (reads the platform data) and the shared
  login, but lock decisions taken in the orchestrator are not yet written back to the platform case.
* Gemini paths (Agent 2 hypotheses, Agent 3 planner, Agent 2 plan drafter) need a key and were exercised only through their
  fallbacks and unit tests in this build.
* Before any real student data: school agreement, parental consent, INPDP (Tunisian data-protection law) compliance, and a human emergency protocol.
