#!/usr/bin/env bash
# Every test suite of the monorepo.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
export ATHAR_DISABLE_LLM=1
echo "== ml";           (cd "$ROOT/ml" && python -m pytest -q tests)
echo "== backend";      (cd "$ROOT/backend" && python -m pytest -q)
echo "== agents 3/4";   (cd "$ROOT/agents" && python -m pytest -q)
echo "== agent2 drafter"; (cd "$ROOT/agents/agent2_plan_drafter" && python -m pytest -q)
echo "== orchestrator"; (cd "$ROOT/orchestrator" && python -m pytest -q && python check_agent.py)
echo "== frontend";     (cd "$ROOT/frontend" && npx tsc --noEmit && npx vitest run)
