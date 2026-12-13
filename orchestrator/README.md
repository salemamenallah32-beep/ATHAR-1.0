# ATHAR orchestrator (LangGraph + API)

**Merged build:** the real agents now live in `agents/` (agent1 = NAJDA ML/DL screening, agent2 = barrier analysis,
agent3 = support planner, agent4 = resource matcher, validator). `GET /agents` shows `real` for each.
Run from this folder with the repo layout intact (it imports `../ml` and `../agents`). Optional env:
`ATHAR_API_URL` + `ATHAR_AGENT_PASSWORD` (Agent 1 reads platform students), `GEMINI_API_KEY` (LLM paths),
`ORCH_REQUIRE_AUTH=1` + `ATHAR_JWT_SECRET` (accept only platform-issued staff tokens). See ../docs/ARCHITECTURE.md.

Runs one student case through: Agent 1 -> surveys -> Agent 2 -> Agent 3 -> Agent 4 -> validator -> human approval -> follow-up (Agent 6).
Four human locks, two pauses, every loop capped. Real agents plug in by dropping a file in `agents/`.

## Setup (from this folder)
    pip install -r requirements.txt
    python -m pytest -q                      # expect: all tests pass
    python orchestrator.py                   # demo run in the terminal
    python -m uvicorn api:app --port 8001    # API, then open http://127.0.0.1:8001/docs

## Add YOUR agent (Members 2, 3, 4, validator)
1. Copy `agents/_template.py` to `agents/<name>.py` where <name> is one of:
   agent1, agent2, agent3, agent4, validator   (survey_check is optional)
2. Implement `def run(state: dict) -> dict` and return ONLY the contract keys (see `schemas.py`).
   Do not return audit / status / validator_runs, and do not import orchestrator.py.
3. Check it:  `python check_agent.py <name>`   -> PASS or the exact fields that are wrong.
4. Commit only your own file on your own branch and open a PR.

## What each agent reads and returns
| File | Reads from state | Returns |
|---|---|---|
| agent1 | case_id (+ barrier_report.missing_info on a re-run) | situation_report, surveys |
| agent2 | situation_report, surveys, survey_responses | barrier_report |
| agent3 | barrier_report (+ validation.issues / human_decision.comment / progress_report on a re-run) | plan |
| agent4 | plan, barrier_report | matches, unmet_needs |
| validator | plan, matches | validation (the orchestrator counts the runs) |

Agents 1 and 3 are called again inside loops: read that feedback or you will repeat the same output.
If your output breaks the contract you are retried once (state["contract_errors"] says what was wrong),
then a mock fallback is used and flagged in the API as `fallbacks`.

## Rules
- Do not edit `orchestrator.py`, `api.py` or `safe.py`. Need a contract change? Ask Moetez (owner of `schemas.py`).
- Settings: NAJDA_STRICT=1 (no fallback, see real errors), NAJDA_AGENT_TIMEOUT=30, NAJDA_FORCE_STUBS=agent2,agent4
