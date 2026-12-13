# Agent 2 - ATHAR / NAJDA AI

Identification des causes pour l'inclusion scolaire (élèves 7-15 ans).

## Architecture

```
athar-agent2/
├── pyproject.toml          # Project config, dependencies
├── .env.example            # Environment template
├── Dockerfile              # Container image
├── contracts/              # Synced JSON schemas from backend
├── src/agent2/
│   ├── __init__.py         # Public API
│   ├── config.py           # Settings (pydantic-settings)
│   ├── main.py             # CLI entry point
│   ├── client/
│   │   └── athar_api.py    # Authenticated async HTTP client
│   ├── schemas/
│   │   ├── context.py      # Input schemas (AgentContext, BuildPayload)
│   │   └── plan.py         # Output schemas (CauseAnalysis, Factor)
│   ├── graph/
│   │   ├── state.py        # LangGraph state
│   │   ├── nodes.py        # Workflow nodes
│   │   └── workflow.py     # Graph definition
│   ├── prompts/
│   │   ├── system.md       # System prompt
│   │   └── analyze.md      # Analysis prompt
│   └── guardrails/
│       └── checks.py       # Deterministic validation
└── tests/
    ├── fixtures/           # Offline test contexts
    ├── test_client.py      # API client tests
    └── test_graph.py       # Workflow & guardrail tests
```

## Quick Start

### 1. Install

```bash
cd athar-agent2
pip install -e ".[dev]"
```

### 2. Configure

```bash
cp .env.example .env
# Edit .env with your GEMINI_API_KEY
```

### 3. Run (online with backend)

```bash
# Start backend first (in athar-backend/)
# python -m uvicorn app.main:app --reload

# Prepare case (run once)
python -m scripts.prepare_case CASE-2026-001

# Run Agent 2
python -m agent2 CASE-2026-001
```

### 4. Run (offline for testing)

```bash
python -m agent2 CASE-2026-001 --offline tests/fixtures/case_transport.json
```

## CLI Options

```bash
python -m agent2 --help

# Online mode (default)
python -m agent2 CASE-2026-001 [--force] [--output result.json] [--no-post]

# Offline mode
python -m agent2 CASE-2026-001 --offline tests/fixtures/case_transport.json [--output result.json]
```

## Environment Variables

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `BACKEND_URL` | No | `http://localhost:8000` | Backend API base URL |
| `AGENT_EMAIL` | Yes | - | Service account email (role: agent) |
| `AGENT_PASSWORD` | Yes | - | Service account password |
| `GEMINI_API_KEY` | Yes | - | Google AI Studio API key |
| `GEMINI_MODEL` | No | `gemini-1.5-flash` | Model to use |
| `REQUEST_TIMEOUT` | No | `30` | HTTP timeout (seconds) |
| `LOG_LEVEL` | No | `INFO` | Logging level |

## Testing

```bash
# Unit tests
pytest tests/ -v

# With coverage
pytest tests/ --cov=src/agent2 --cov-report=term-missing
```

## Docker

```bash
# Build
docker build -t athar-agent2 .

# Run
docker run --env-file .env athar-agent2 CASE-2026-001
```

## Workflow

1. **Fetch Context** - GET `/cases/{id}/agent-context` from backend
2. **Prepare Payload** - Minimize data for Gemini (build_payload)
3. **Call Gemini** - Structured output with system prompt
4. **Validate** - Deterministic checks (guardrails)
5. **Retry** - Up to 2 attempts on validation failure
6. **Format Output** - Add model_version
7. **Post Result** - POST `/cases/{id}/cause-analysis`

## Guardrails (Deterministic)

- Remove invented sources
- Downgrade `confirmed` → `hypothesis` if no valid sources
- Downgrade `high` → `medium` confidence if < 2 sources
- Block banned diagnostic terms (dyslexie, TDAH, autisme, etc.)
- Validate support classes, statuses, confidence levels
- Require `record` source for `accessibility` factors

## Contracts

JSON schemas in `contracts/` are synced from `athar-backend/contracts/schemas/`:
- `agent_context.schema.json` - Input
- `agent2_cause_analysis.schema.json` - Output
- `agent3_plan_draft.schema.json` - Next agent input
- `agent4_resource_matches.schema.json`
- `agent6_progress_report.schema.json`
- `questionnaire_answers.schema.json`
- `human_lock_decision.schema.json`
- `validator_report.schema.json`

## Sync Contracts

```bash
# From repo root
cp athar-backend/contracts/schemas/*.schema.json athar-agent2/contracts/
```