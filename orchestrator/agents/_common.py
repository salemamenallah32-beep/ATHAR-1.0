"""Shared helpers for the real ATHAR agents plugged into the orchestrator.

- puts ../ml (NAJDA ML/DL package) and ../agents (Agent 3 / Agent 4 packages) on sys.path
- an optional client for the ATHAR platform API (backend), used by Agent 1 to screen a real student
- a tiny optional Gemini helper (only used when GEMINI_API_KEY is set; every output is re-validated)
"""
from __future__ import annotations

import json
import os
import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]            # repository root (ATHAR/)
ML_DIR = Path(os.getenv("NAJDA_ML_DIR", ROOT / "ml"))
AGENTS_DIR = Path(os.getenv("ATHAR_AGENTS_DIR", ROOT / "agents"))
CATALOGUE = Path(__file__).resolve().parents[1] / "data" / "resources_catalogue.json"
for p in (ML_DIR, AGENTS_DIR):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))


# ---------------------------------------------------------------- backend (optional)
_token: dict = {"value": None, "exp": 0.0}


def backend_url() -> str | None:
    url = os.getenv("ATHAR_API_URL", "").rstrip("/")
    return url or None


def backend_get(path: str, timeout: float = 20.0):
    """GET on the platform API with the agents' service account. Returns JSON or raises."""
    import httpx
    base = backend_url()
    if not base:
        raise RuntimeError("ATHAR_API_URL not set")
    if not _token["value"] or time.time() > _token["exp"]:
        email = os.getenv("ATHAR_AGENT_EMAIL", "agents@athar.demo")
        pw = os.getenv("ATHAR_AGENT_PASSWORD")
        if not pw:
            raise RuntimeError("ATHAR_AGENT_PASSWORD not set")
        r = httpx.post(f"{base}/auth/login", json={"email": email, "password": pw}, timeout=timeout)
        r.raise_for_status()
        body = r.json()
        _token.update(value=body["access_token"], exp=time.time() + body.get("expires_in", 3600) - 60)
    r = httpx.get(f"{base}{path}", headers={"Authorization": f"Bearer {_token['value']}"}, timeout=timeout)
    r.raise_for_status()
    return r.json()


# ---------------------------------------------------------------- LLM (optional)
def gemini_json(system: str, user: str, timeout_s: float = 25.0) -> dict | None:
    """Ask Gemini for a JSON object. Returns None when no key is set or anything goes wrong."""
    if not os.getenv("GEMINI_API_KEY") or os.getenv("ATHAR_DISABLE_LLM") == "1":
        return None
    try:
        from google import genai
        client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
        resp = client.models.generate_content(
            model=os.getenv("GEMINI_MODEL", "gemini-2.5-flash"), contents=user,
            config={"system_instruction": system, "response_mime_type": "application/json", "temperature": 0.1})
        text = (resp.text or "").strip()
        text = re.sub(r"^```(?:json)?|```$", "", text).strip()
        out = json.loads(text)
        return out if isinstance(out, dict) else None
    except Exception:
        return None


def load_catalogue() -> list[dict]:
    with open(CATALOGUE, encoding="utf-8") as f:
        return json.load(f)


def flatten(obj) -> str:
    """Any survey answer (dict / list / str) -> lower-case text 'key value key value'."""
    if obj is None:
        return ""
    if isinstance(obj, dict):
        return " ".join(f"{k} {flatten(v)}" for k, v in obj.items()).lower()
    if isinstance(obj, (list, tuple)):
        return " ".join(flatten(x) for x in obj).lower()
    return str(obj).lower()
