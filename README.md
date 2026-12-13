ATHAR — AI-Powered Early Support Intelligence System
Hackathon Dauphine Tunis 2026 · AI for Inclusion · EY × UNDP

ATHAR is an early-support intelligence system designed to help schools detect possible signs of disengagement, investigate support needs, coordinate personalized interventions, and monitor progress. It supports qualified professionals; it does not diagnose students or make sensitive decisions autonomously.

Table of Contents
- Overview
- Problem
- Solution
- End-to-End Architecture
- AI Components
- Data Architecture
- Human-in-the-Loop
- Repository Structure
- Technology Stack
- Getting Started
- Running the Agents
- Running the Backend
- Tests
- Environment Variables
- Privacy and Responsible AI
- Prototype Scope
- Team
- Disclaimer
Overview

ATHAR combines Machine Learning screening, specialized AI agents, resource matching, deterministic validation, human approval checkpoints, and case management in a traceable workflow.

Core principle: AI identifies potential support needs and proposes actions. Authorized people remain responsible for sensitive recommendations and decisions.

Problem

A student may gradually disengage from school due to repeated absences, declining academic performance, learning difficulties, accessibility barriers, transportation issues, or social challenges. These signals can be fragmented across school records, teachers, families, and support staff.

ATHAR addresses the challenge:
How can fragmented educational signals be transformed into explainable, personalized, and human-supervised support?

Solution
1. Screen educational indicators for possible risk signals.
2. Create or update a pseudonymous case.
3. Summarize the situation and prepare targeted questionnaires.
4. Analyze authorized responses, distinguishing confirmed facts, hypotheses, and unknowns.
5. Generate a structured support plan.
6. Match recommendations to verified resources.
7. Validate the plan technically and through authorized human review.
8. Monitor progress and propose follow-up actions.
End-to-End Architecture
```mermaid
flowchart TD
    A["Educational Data: Attendance · Grades · Progress · Reports"] --> B["Data Validation"]
    B --> C["Pseudonymization & Feature Engineering"]
    C --> D["ML Screening"]
    D --> E["ATHAR Case"]
    E --> F["LangGraph Orchestrator"]
    F --> G["Agent 1: Situation Analyzer & Survey Generator"]
    G --> H["Human Lock 1: Survey Approval"]
    H --> I["Agent 2: Cause Identification"]
    I --> J["Human Lock 2: Cause Validation"]
    J --> K["Agent 3: Support Planner"]
    K --> L["Agent 4: Expert & Resource Matcher (RAG)"]
    L --> M["Rules-based Plan Validator"]
    M --> N["Qualified Expert Review"]
    N --> O["Human Lock 3: Final Plan Approval"]
    O --> P["Support Activation"]
    P --> Q["Agent 5: Follow-up Evaluator"]
    Q --> R["Human Lock 4: Maintain · Adapt · Close"]
    R -->|Adapt| K
    R -->|New signal| D
    B -->|Invalid data| S["Reject / Audit Event"]
```
AI Components
Component	Responsibility	Output
ML Screening	Detect patterns in attendance and academic progression requiring attention	Screening result / signals
Agent 1 — Situation Analyzer & Survey Generator	Summarize signals and prepare targeted questionnaires	Situation summary and questionnaire drafts
Agent 2 — Cause Identification	Analyze stakeholder responses; separate facts, hypotheses, unknowns	Structured cause analysis
Agent 3 — Support Planner	Generate objectives, actions, owners, deadlines, indicators	Support-plan draft
Agent 4 — Expert & Resource Matcher	Match recommendations to resource records using criteria and compatibility	MATCH_FOUND, PARTIAL_MATCH, NO_MATCH_FOUND, or pending review
Rules-based Plan Validator	Check mandatory plan requirements and business rules	valid or needs_revision with checks
Agent 5 — Follow-up Evaluator	Compare initial/current indicators and propose follow-up	Maintain, adapt, reassess, or propose closure
LangGraph Orchestrator	Coordinate state, transitions, interruptions, and correction loops	Workflow state


Agent 3 — Support Planner

Located in agent3_support_planner/. Implemented with Python, Pydantic, the Google GenAI SDK, and Gemini gemini-2.5-flash. It generates a structured support-plan draft. The plan remains in draft status with human approval pending; it is not activated autonomously.

Agent 4 — Expert & Resource Matcher

Located in agent4_expert_matcher/. The matcher evaluates domain, verified qualifications, location, language, modality, and availability. Its structured result includes matching status and rationale. A match is not a professional approval or guarantee of suitability.

Data Architecture

Data sources
- Structured educational data: attendance, grades, academic progression.
- Authorized teacher, family, and school-support observations/reports.
- Targeted questionnaires approved for distribution.
  Processing pipeline
  Ingestion → Validation → Pseudonymization → Feature Engineering
  → ML Screening → Case Workflow → Agent Processing
The backend is organized around relational entities such as students (with identity separation), events, cases, signals, questionnaires, factors, cause analyses, plans, actions, resources, matches, progress reports, users, human validations, and audit logs.

Human-in-the-Loop
Checkpoint	Purpose
Lock 1 — Survey	Approve, modify, or reject questionnaires before sending
Lock 2 — Causes	Validate cause analysis or request more information
Qualified expert review	Review recommendations requiring specialized competence
Lock 3 — Plan	Approve, modify, or reject the plan before activation
Lock 4 — Follow-up	Decide to maintain, adapt, or close the case


The deterministic validator checks technical/business constraints. Human validation handles judgment and professional competence.

Repository Structure
ATHAR/
├── athar-backend/
│   ├── app/
│   │   ├── routers/          # API endpoints
│   │   ├── services/         # Workflow services, locks, validation
│   │   ├── models.py         # SQLModel database models
│   │   ├── schemas.py        # API/data schemas
│   │   ├── enums.py          # Workflow states, roles, decisions
│   │   ├── security.py       # Authentication and authorization
│   │   ├── db.py             # Database engine and sessions
│   │   ├── audit.py          # Audit logging
│   │   └── main.py           # FastAPI entry point
│   ├── contracts/            # Shared contracts
│   ├── data/                 # Data assets / fixtures
│   ├── docs/                 # Backend documentation
│   ├── scripts/              # Utility scripts
│   └── tests/                # Backend tests
├── agent3_support_planner/
│   ├── agent3.py
│   ├── schemas.py
│   ├── list_models.py
│   ├── requirements.txt
│   ├── test_agent3.py
│   └── test_schemas.py
├── agent4_expert_matcher/
│   ├── agent4.py
│   ├── schemas.py
│   ├── test_agent4.py
│   └── test_schemas.py
└── README.md
This tree reflects modules currently known from the repository context. Update it when the actual tree changes.

Technology Stack
Layer	Technology / approach
Backend API	Python, FastAPI
Relational data modeling	SQLModel / SQLAlchemy
Contracts	Pydantic
Authentication	JWT, bcrypt
Agent 3 LLM	Google Gemini gemini-2.5-flash
Orchestration	LangGraph (workflow architecture)
Resource retrieval	Embeddings / semantic retrieval + metadata matching (RAG approach)
Plan validation	Deterministic rules engine
Auditability	Append-only audit log
Tests	Python test scripts and backend tests


Getting Started

Prerequisites
- Git
- Python environment compatible with project dependencies
- Gemini API key to run Agent 3
- PowerShell or a compatible shell
Clone the repository:
git clone https://github.com/noh-rgb/ATHAR.git
cd ATHAR
Agent 3 virtual environment
cd agent3_support_planner
python -m venv .venv
.\\.venv\\Scripts\\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Create agent3_support_planner/.env:
GEMINI_API_KEY=your_gemini_api_key_here
Never commit .env files or API keys.

Running the Agents

Agent 3 — Support Planner

From repository root:
python agent3_support_planner/test_schemas.py
python agent3_support_planner/test_agent3.py
The end-to-end test uses a sample case and validates the generated plan. A generated JSON artifact may be created locally; commit only sanitized fixtures when intentionally needed.

Agent 4 — Expert & Resource Matcher

Install Pydantic in the active environment:
python -m pip install pydantic
Run schema and matching tests:
python agent4_expert_matcher/test_schemas.py
python agent4_expert_matcher/test_agent4.py
Tests use fictitious cases/resources and cover full, partial, and no-match outcomes.

Running the Backend
cd athar-backend
python -m venv .venv
.\\.venv\\Scripts\\Activate.ps1
python -m pip install --upgrade pip
Install dependencies from the dependency file present in this directory (e.g. requirements.txt, if provided):
pip install -r requirements.txt
Run the FastAPI app:
uvicorn app.main:app --reload
API docs (default local server):
- Swagger UI: http://127.0.0.1:8000/docs
- ReDoc: http://127.0.0.1:8000/redoc
Confirm the backend's dependency filename and environment configuration from the backend directory before setting up a clean machine.

Tests

Agent tests from repository root:
python agent3_support_planner/test_schemas.py
python agent3_support_planner/test_agent3.py
python agent4_expert_matcher/test_schemas.py
python agent4_expert_matcher/test_agent4.py
Backend tests, from athar-backend/:
pytest
Use synthetic or anonymized cases in tests. Never use identifiable student data in test fixtures.

Environment Variables
Variable	Used by	Description
GEMINI_API_KEY	Agent 3	API key for Gemini access
Backend environment variables	Backend	Database, authentication, and runtime configuration defined by backend setup


Store secrets in local .env files or a secret manager. Never commit keys, passwords, tokens, or identifiable student data.

Privacy and Responsible AI
- Pseudonymization: agents use case identifiers rather than student names.
- Identity separation: student identity is isolated from agent-facing case data.
- Role-based access: users are restricted to authorized cases and actions.
- Human oversight: sensitive recommendations and plan activation require authorized review.
- No automated diagnosis: ATHAR does not diagnose medical, psychological, or learning conditions.
- No autonomous exclusion: screening must not be used to punish or exclude students.
- Traceability: workflow actions and decisions are recorded in audit logs.
- Resource grounding: matching uses resource records and reports missing criteria or unavailable resources.
- Data minimization: process only information necessary for support.
Prototype Scope

Implemented / tested modules known
- Agent 3: structured support-plan generation using Gemini and Pydantic; draft and pending-human-approval status.
- Agent 4: schema contracts and resource matching; test cases for full, partial, and no match.
- Backend foundation: FastAPI structure, relational models, security utilities, audit logging, workflow locks, and deterministic plan validation.
Architecture / integration scope
- Full LangGraph orchestration across screening, questionnaires, agents, resource matching, reviews, and follow-up.
- Integration of the screening model, agents, backend, and user interface.
- Operational deployment and evaluation on real, appropriately governed data.
  Update this section as integration progresses. Claim a feature is implemented only when it is present in the repository and verified through a test or working demo.
Team

ATHAR is developed by a team of six for Hackathon Dauphine Tunis 2026 — AI for Inclusion.
Team member	Responsibility
Ines Kalia (M1)	Machine Learning screening model + Agent 1 — Situation Analyzer & Survey Generator
Amen Allah Salem (M2)	Agent 2 — Cause Identification
Roua Ben Fraj (M3)	Agent 3 — Support Planner + Agent 4 — Expert & Resource Matcher
Moetez Ghouma (M4)	Agent 5 — Follow-up Evaluator + AI workflow orchestration
Hiba Ghozzi (M5)	Frontend development and user interface
Nouha Trabelsi (M6)	Backend integration and coordination of backend components


Disclaimer

ATHAR is a decision-support prototype for authorized educational and support professionals. It is not a diagnostic tool, does not replace professional judgment, and must not be used as the sole basis for decisions affecting a student's education, rights, or access to services.
ATHAR — A child should not disappear from the system before the system notices they need support.
