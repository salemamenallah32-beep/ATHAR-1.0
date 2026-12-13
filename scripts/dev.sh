#!/usr/bin/env bash
# Run the whole stack locally without Docker:  ./scripts/dev.sh   (Ctrl+C stops everything)
# Needs: Python 3.11+, Node 20+, and once:  ./scripts/install.sh
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
export ATHAR_JWT_SECRET="${ATHAR_JWT_SECRET:-dev-only-athar-secret-0123456789abcdef}"
export ATHAR_CORS_ORIGINS="http://localhost:5173,http://127.0.0.1:5173"
trap 'kill 0' EXIT

(cd "$ROOT/backend" && [ -f athar.db ] || python -m app.seed) >/dev/null
(cd "$ROOT/backend" && uvicorn app.main:app --port 8000) &
sleep 3
(cd "$ROOT/orchestrator" && ORCH_REQUIRE_AUTH=1 ATHAR_API_URL=http://127.0.0.1:8000 \
   ATHAR_AGENT_PASSWORD="${ATHAR_AGENT_PASSWORD:-Athar2026!}" uvicorn api:app --port 8001) &
(cd "$ROOT/frontend" && VITE_API_URL=http://localhost:8000 VITE_ORCHESTRATOR_URL=http://localhost:8001 npx vite --port 5173) &
echo "web http://localhost:5173 | API http://localhost:8000/docs | orchestrator http://localhost:8001/docs"
echo "log in as cm1@athar.demo / Athar2026!"
wait
