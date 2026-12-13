import json
import os
import threading
import time

from fastapi import Body, Depends, FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from langgraph.types import Command
from pydantic import BaseModel, ValidationError

from orchestrator import build_graph
from registry import NAMES, load_real
from schemas import INPUT_MODELS

# Which dashboard screen to show for each pause point (read from graph.get_state().next)
SCREENS = {
    "survey_lock": "survey_review",        # Lock 1
    "wait_responses": "survey_responses",  # waiting for family / teacher / staff answers
    "cause_lock": "cause_validation",      # Lock 2
    "plan_lock": "plan_approval",          # Lock 3
    "wait_followup": "followup_data",      # waiting for new indicators
    "followup_lock": "followup_decision",  # Lock 4
}

# The "action" values each lock accepts. Anything else would crash the graph's routing,
# so the API rejects it with a clear message instead.
ALLOWED = {
    "survey_lock": {"approve", "edit", "reject"},
    "cause_lock": {"validate", "correct", "request_more"},
    "plan_lock": {"approve", "modify", "reject"},
    "followup_lock": {"maintain", "adapt", "reassess", "close"},
}


class NewCase(BaseModel):
    case_id: str
    student_id: str | None = None      # pseudonymous id only, never a name
    features: dict | None = None       # optional ML feature row (see backend GET /ml/info)


STAFF_ROLES = {"case_manager", "authorized_reviewer", "agent"}


def make_auth(secret):
    """Same JWT as the platform API (shared ATHAR_JWT_SECRET). No secret configured -> open (local dev/tests)."""
    def dep(authorization: str | None = Header(default=None)):
        if not secret:
            return None
        import jwt
        if not authorization or not authorization.lower().startswith("bearer "):
            raise HTTPException(401, "missing bearer token (log in on the platform API)")
        try:
            claims = jwt.decode(authorization.split(" ", 1)[1], secret, algorithms=["HS256"])
        except jwt.PyJWTError:
            raise HTTPException(401, "invalid or expired token")
        if claims.get("role") not in STAFF_ROLES:
            raise HTTPException(403, "role not allowed on the orchestrator")
        return claims
    return dep


def create_app(graph=None, sources=None, auth_secret=None):
    if graph is None:                       # production: real agents where files exist, stubs elsewhere
        overrides, sources = load_real()
        graph = build_graph(overrides)
        print("[agents]", {k: v for k, v in sources.items()})
    sources = sources or {}
    lock = threading.Lock()          # one graph call at a time: simple and safe for the demo
    known = set()

    secret = auth_secret if auth_secret is not None else (
        os.getenv("ATHAR_JWT_SECRET", "") if os.getenv("ORCH_REQUIRE_AUTH") == "1" else "")
    auth = Depends(make_auth(secret))
    app = FastAPI(title="ATHAR orchestrator API (LangGraph multi-agent workflow)")
    origins = os.getenv("ATHAR_CORS_ORIGINS", "*").split(",")
    app.add_middleware(CORSMiddleware, allow_origins=origins,
                       allow_methods=["*"], allow_headers=["*"])
    meta = {}                         # case_id -> {student_id, created_at}

    def cfg(cid):
        return {"configurable": {"thread_id": cid}, "recursion_limit": 50}

    def view(cid):
        snap = graph.get_state(cfg(cid))
        paused = snap.next[0] if snap.next else None
        payload = None
        if snap.tasks and snap.tasks[0].interrupts:
            payload = snap.tasks[0].interrupts[0].value     # what the paused screen needs to show
        return {"case_id": cid,
                "paused_at": paused,
                "screen": SCREENS.get(paused, "closed"),
                "allowed_actions": sorted(ALLOWED.get(paused, [])),
                "payload": payload,
                "status": snap.values.get("status"),
                "fallbacks": snap.values.get("fallbacks", []),
                "state": snap.values}

    def need(cid):
        if cid not in known:
            raise HTTPException(404, f"unknown case {cid}")

    @app.get("/health")
    def health():
        return {"ok": True}

    @app.get("/agents", dependencies=[auth])
    def agents():                    # which agents are real and which are still stubs
        return {**{n: sources.get(n, "stub") for n in NAMES}, "agent6": "real"}

    @app.get("/screens")
    def screens():                   # handy for the frontend dev: the full map in one call
        return {"screens": SCREENS, "allowed_actions": {k: sorted(v) for k, v in ALLOWED.items()}}

    @app.get("/cases", dependencies=[auth])
    def list_cases():
        out = []
        for cid in sorted(known):
            v = view(cid)
            out.append({"case_id": cid, "student_id": meta.get(cid, {}).get("student_id"),
                        "created_at": meta.get(cid, {}).get("created_at"), "status": v["status"],
                        "paused_at": v["paused_at"], "screen": v["screen"], "fallbacks": len(v["fallbacks"])})
        return out

    @app.post("/cases", status_code=201, dependencies=[auth])
    def create_case(body: NewCase):
        with lock:
            if body.case_id in known:
                raise HTTPException(409, "case already exists")
            known.add(body.case_id)
            meta[body.case_id] = {"student_id": body.student_id,
                                  "created_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
            init = {"case_id": body.case_id}
            if body.student_id:
                init["student_id"] = body.student_id
            if body.features:
                init["features"] = body.features
            graph.invoke(init, cfg(body.case_id))
            return view(body.case_id)

    @app.get("/cases/{cid}", dependencies=[auth])
    def get_case(cid: str):
        need(cid)
        return view(cid)

    @app.post("/cases/{cid}/resume", dependencies=[auth])
    def resume(cid: str, body: dict = Body(...)):
        """Resume the paused graph with the human decision or the new data."""
        need(cid)
        with lock:
            at = view(cid)["paused_at"]
            if at is None:
                raise HTTPException(409, "case is finished")
            allowed = ALLOWED.get(at)
            if allowed and body.get("action") not in allowed:
                raise HTTPException(422, {"error": "invalid action", "paused_at": at,
                                          "allowed": sorted(allowed)})
            model = INPUT_MODELS.get(at)             # shape check: a missing field must not crash the graph
            if model:
                try:
                    body = model.model_validate(body).model_dump(exclude_none=True)
                except ValidationError as e:
                    raise HTTPException(422, {"error": "invalid payload", "paused_at": at,
                                              "details": json.loads(e.json(include_url=False))})
            graph.invoke(Command(resume=body), cfg(cid))
            return view(cid)

    @app.get("/cases/{cid}/audit", dependencies=[auth])
    def audit(cid: str):
        need(cid)
        return graph.get_state(cfg(cid)).values.get("audit", [])

    @app.get("/cases/{cid}/events")
    def events(cid: str, token: str | None = None):
        """Server-Sent Events: replays the audit log, then streams new entries until the case ends.
        EventSource cannot send headers, so the token may be passed as ?token=..."""
        if secret:
            make_auth(secret)(f"Bearer {token}" if token else None)
        need(cid)

        def gen():
            sent = 0
            while True:
                snap = graph.get_state(cfg(cid))
                entries = snap.values.get("audit", [])
                for e in entries[sent:]:
                    yield f"data: {json.dumps(e)}\n\n"
                sent = len(entries)
                if not snap.next:
                    break
                time.sleep(0.5)

        return StreamingResponse(gen(), media_type="text/event-stream",
                                 headers={"Cache-Control": "no-cache"})

    return app


app = create_app()
