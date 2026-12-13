#!/usr/bin/env bash
# One-time install (use a virtualenv). Torch CPU wheel first, to avoid the large CUDA build.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
pip install --extra-index-url https://download.pytorch.org/whl/cpu torch
pip install -r "$ROOT/backend/requirements.txt" -r "$ROOT/ml/requirements.txt" \
            -r "$ROOT/orchestrator/requirements.txt" -r "$ROOT/agents/requirements.txt"
pip install -e "$ROOT/agents/agent2_plan_drafter[dev]"   # optional LLM plan drafter
(cd "$ROOT/frontend" && npm ci)
