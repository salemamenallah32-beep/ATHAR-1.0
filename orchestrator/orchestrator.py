import operator
from datetime import datetime, timezone
from typing import TypedDict, Annotated
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver
from langgraph.types import interrupt, Command

from agent6 import evaluate
from safe import run_safely


# ---------- STATE ----------
class CaseState(TypedDict, total=False):
    case_id: str
    student_id: str                # optional: pseudonymous id (platform API STU-0001 or dataset STU-00042)
    features: dict                 # optional: ML feature row sent when the case is opened
    contract_errors: list
    situation_report: dict
    surveys: list
    survey_responses: dict
    responses_complete: bool
    barrier_report: dict
    plan: dict
    matches: list
    unmet_needs: list              # needs with no validated resource (Agent 4)
    validation: dict
    human_decision: dict
    baseline_indicators: dict      # snapshot taken when a plan is activated (Agent 6 compares to this)
    followup_data: dict
    progress_report: dict
    support_profile: dict
    status: str
    # loop guards
    investigation_rounds: int
    validator_runs: int
    reminders: int
    # REDUCER: updates to this key are ADDED to the list instead of overwriting it.
    # That is how we get an append-only audit log for free.
    audit: Annotated[list, operator.add]
    # every time a mock fallback replaced a failing agent (the UI should show a warning)
    fallbacks: Annotated[list, operator.add]


def log(node, actor, **detail):
    return {"node": node, "actor": actor,
            "ts": datetime.now(timezone.utc).isoformat(), **detail}


FORBIDDEN = ["dyslexia", "autism", "disorder", "handicap"]


# ---------- STUB AGENTS (teammates replace these) ----------
def agent1(state):
    return {"situation_report": {
                "signal_detected": True,
                "indicators": {"attendance_rate": 62, "math_score": 8.5},
                "signals": [{"signal": "attendance_decline", "source": "attendance_records"}],
                "categories": ["LEARNING_SUPPORT", "ATTENDANCE_ACCESS"]},
            "surveys": [{"to": "family", "questions": ["Does the student face transport difficulties?"]},
                        {"to": "teacher", "questions": ["Where does the student struggle in math?"]},
                        {"to": "staff", "questions": ["Is any tutoring already assigned?"]}],
            "status": "surveys_drafted",
            "audit": [log("agent1", "system")]}


def survey_check(state):       # automatic question validation (neutral, no diagnosis)
    text = str(state["surveys"]).lower()
    issues = [w for w in FORBIDDEN if w in text]
    return {"audit": [log("survey_check", "system", issues=issues)]}


def agent2(state):
    return {"barrier_report": {
                "confirmed": [{"factor": "transport", "source": "family_survey"},
                              {"factor": "pedagogical", "source": "teacher_survey"}],
                "hypotheses": [], "unknown": [],
                "missing_info": [],        # non-empty => loops back to Agent 1 for new questions
                "schema_ok": True},        # Agent 2 retries its JSON once; if still invalid => False
            "audit": [log("agent2", "system")]}


def agent3(state):
    return {"plan": {"actions": [
                {"id": "A1", "what": "Weekly math tutoring", "owner": "teacher",
                 "due": "4 weeks", "success_criteria": "math_score >= 10"},
                {"id": "A2", "what": "Transport assistance referral", "owner": "counselor",
                 "due": "2 weeks", "success_criteria": "attendance_rate >= 80"}]},
            "audit": [log("agent3", "system")]}


def agent4(state):
    return {"matches": [{"resource_id": "RES-001", "name": "Demo tutoring program"},
                        {"resource_id": "RES-002", "name": "Demo transport aid"}],
            "audit": [log("agent4", "system")]}


def validator(state):
    issues = []
    for a in state["plan"]["actions"]:
        for k in ("owner", "due", "success_criteria"):
            if not a.get(k):
                issues.append(f"{a['id']}: missing {k}")
    text = str(state["plan"]).lower()
    issues += [f"forbidden term: {w}" for w in FORBIDDEN if w in text]
    return {"validation": {"passed": not issues, "issues": issues},
            "audit": [log("validator", "system", passed=not issues)]}


# ---------- MY NODES: the 4 human locks, the 2 pauses, Agent 6 ----------
def survey_lock(state):                                    # LOCK #1
    d = interrupt({"type": "survey_approval", "surveys": state["surveys"]})
    upd = {"human_decision": d, "audit": [log("lock1_survey", "human", action=d["action"])]}
    if d["action"] == "edit":
        upd["surveys"] = d["surveys"]
    return upd


def dispatch(state):
    return {"status": "surveys_sent", "reminders": 0,
            "audit": [log("dispatch", "system")]}


def wait_responses(state):                                 # PAUSE: waiting for family/teacher/staff
    r = interrupt({"type": "awaiting_responses", "surveys": state["surveys"]})
    merged = {**state.get("survey_responses", {}), **r}    # keep earlier answers when a reminder arrives
    complete = all(merged.get(k) for k in ("family", "teacher", "staff"))  # "I don't know" counts
    return {"survey_responses": merged, "responses_complete": complete,
            "audit": [log("responses", "human", complete=complete)]}


def remind(state):
    return {"reminders": state.get("reminders", 0) + 1, "status": "IncompleteResponses",
            "audit": [log("remind", "system")]}


def more_questions(state):
    return {"investigation_rounds": state.get("investigation_rounds", 0) + 1,
            "audit": [log("more_questions", "system")]}


def cause_lock(state):                                     # LOCK #2
    b = state["barrier_report"]
    d = interrupt({"type": "cause_validation", "barrier_report": b,
                   "manual_review": not b.get("schema_ok", True)})
    upd = {"human_decision": d, "audit": [log("lock2_causes", "human", action=d["action"])]}
    if d["action"] == "correct":
        upd["barrier_report"] = d["barrier_report"]
    return upd


def plan_lock(state):                                      # LOCK #3
    escalated = not state["validation"]["passed"]          # validator gave up after 3 runs
    d = interrupt({"type": "plan_approval", "plan": state["plan"],
                   "matches": state.get("matches", []), "validation": state["validation"],
                   "escalated": escalated})                # UI shows a warning banner
    upd = {"human_decision": d,
           "audit": [log("lock3_plan", "human", action=d["action"], escalated=escalated,
                         override_reason=d.get("comment") if escalated else None)]}
    if d["action"] == "modify":
        upd["plan"] = d["plan"]
    if d["action"] in ("modify", "reject"):
        upd["validator_runs"] = 0                          # fresh correction budget
    return upd


def activate(state):
    profile = state.get("support_profile", {"history": []})
    profile["confirmed_needs"] = state["barrier_report"].get("confirmed", [])
    profile["interventions"] = [{**a, "status": "planned"} for a in state["plan"]["actions"]]
    profile["history"].append({"event": "plan_approved"})
    return {"support_profile": profile, "status": "plan_active",
            "baseline_indicators": state["situation_report"]["indicators"],
            "validator_runs": 0, "investigation_rounds": 0,
            "audit": [log("activate", "system")]}


def wait_followup(state):                                  # PAUSE: new data (a button in the demo)
    data = interrupt({"type": "awaiting_followup"})
    return {"followup_data": data, "audit": [log("followup_data", "human")]}


def agent6(state):                                         # PROPOSES only; the logic lives in agent6.py
    out = evaluate(state)                                  # pass llm=your_function to polish the summary
    return {**out, "audit": [log("agent6", "system", proposal=out["progress_report"]["proposal"])]}


def followup_lock(state):                                  # LOCK #4: nothing closes automatically
    d = interrupt({"type": "followup_decision", "progress_report": state["progress_report"]})
    return {"human_decision": d, "audit": [log("lock4_followup", "human", action=d["action"])]}


def finalize(state):
    profile = state["support_profile"]
    profile["history"].append({"event": "case_closed",
                               "reason": state["human_decision"].get("comment", "")})
    return {"support_profile": profile, "status": "closed", "audit": [log("finalize", "system")]}


# ---------- ROUTING ----------
def r_agent1(s):    return "surveys" if s["situation_report"]["signal_detected"] else "end"
def r_survey(s):    return {"approve": "dispatch", "edit": "recheck", "reject": "regen"}[s["human_decision"]["action"]]
def r_responses(s): return "analyze" if s["responses_complete"] or s.get("reminders", 0) >= 2 else "remind"
def r_agent2(s):
    b = s["barrier_report"]
    return "investigate" if b.get("missing_info") and s.get("investigation_rounds", 0) < 2 else "lock2"
def r_cause(s):     return "more" if s["human_decision"]["action"] == "request_more" else "plan"
def r_validator(s): return "human" if s["validation"]["passed"] or s["validator_runs"] >= 3 else "revise"
def r_plan(s):      return s["human_decision"]["action"]            # approve | modify | reject
def r_followup(s):  return s["human_decision"]["action"]            # maintain | adapt | reassess | close


# ---------- GRAPH ----------
AGENT_NODES = dict(agent1=agent1, survey_check=survey_check, agent2=agent2,
                   agent3=agent3, agent4=agent4, validator=validator)


def as_node(name, fn):
    """Run any agent (stub or real) safely: timeout, contract check, one retry, then fall back to the
    stub's mock JSON. The orchestrator adds the audit entries and OWNS the loop counters."""
    def node(state):
        out, notes, fb = run_safely(name, fn, AGENT_NODES[name], state, log)
        result = {k: v for k, v in out.items() if k != "audit"}
        detail = {"passed": result["validation"]["passed"]} if name == "validator" else {}
        result["audit"] = notes + [log(name, "fallback" if fb else "system", **detail)]
        if fb:
            result["fallbacks"] = [fb]
        if name == "validator":
            result["validator_runs"] = state.get("validator_runs", 0) + 1
        return result
    node.__name__ = name
    return node


def build_graph(overrides=None):
    """overrides lets teammates (and tests) swap any agent: build_graph({"agent2": my_fn})."""
    a = {**AGENT_NODES, **(overrides or {})}
    g = StateGraph(CaseState)
    nodes = dict(agent1=as_node("agent1", a["agent1"]), survey_check=as_node("survey_check", a["survey_check"]), survey_lock=survey_lock,
                 dispatch=dispatch, wait_responses=wait_responses, remind=remind,
                 agent2=as_node("agent2", a["agent2"]), more_questions=more_questions, cause_lock=cause_lock,
                 agent3=as_node("agent3", a["agent3"]), agent4=as_node("agent4", a["agent4"]), validator=as_node("validator", a["validator"]),
                 plan_lock=plan_lock, activate=activate, wait_followup=wait_followup,
                 agent6=agent6, followup_lock=followup_lock, finalize=finalize)
    for name, fn in nodes.items():
        g.add_node(name, fn)

    g.add_edge(START, "agent1")
    g.add_conditional_edges("agent1", r_agent1, {"surveys": "survey_check", "end": END})
    g.add_edge("survey_check", "survey_lock")
    g.add_conditional_edges("survey_lock", r_survey,
                            {"dispatch": "dispatch", "recheck": "survey_check", "regen": "agent1"})
    g.add_edge("dispatch", "wait_responses")
    g.add_conditional_edges("wait_responses", r_responses, {"analyze": "agent2", "remind": "remind"})
    g.add_edge("remind", "wait_responses")
    g.add_conditional_edges("agent2", r_agent2, {"investigate": "more_questions", "lock2": "cause_lock"})
    g.add_edge("more_questions", "agent1")
    g.add_conditional_edges("cause_lock", r_cause, {"plan": "agent3", "more": "more_questions"})
    g.add_edge("agent3", "agent4")
    g.add_edge("agent4", "validator")
    g.add_conditional_edges("validator", r_validator, {"human": "plan_lock", "revise": "agent3"})
    g.add_conditional_edges("plan_lock", r_plan,
                            {"approve": "activate", "modify": "validator", "reject": "agent3"})
    g.add_edge("activate", "wait_followup")
    g.add_edge("wait_followup", "agent6")
    g.add_edge("agent6", "followup_lock")
    g.add_conditional_edges("followup_lock", r_followup,
                            {"maintain": "wait_followup", "adapt": "agent3",
                             "reassess": "agent1", "close": "finalize"})
    g.add_edge("finalize", END)
    return g.compile(checkpointer=MemorySaver())


# ---------- DEMO RUN ----------
if __name__ == "__main__":
    graph = build_graph()
    cfg = {"configurable": {"thread_id": "CASE-001"}, "recursion_limit": 50}

    def where():
        nxt = graph.get_state(cfg).next
        print("paused at:", nxt[0] if nxt else "END")

    graph.invoke({"case_id": "CASE-001"}, cfg);                                where()  # survey_lock
    graph.invoke(Command(resume={"action": "approve"}), cfg);                  where()  # wait_responses
    graph.invoke(Command(resume={"family": {"transport": "difficult"}}), cfg); where()  # incomplete -> remind -> waits again
    graph.invoke(Command(resume={"teacher": {"math": "struggling"},
                                 "staff": {"tutoring": "none"}}), cfg);        where()  # cause_lock
    graph.invoke(Command(resume={"action": "validate"}), cfg);                 where()  # plan_lock
    graph.invoke(Command(resume={"action": "approve"}), cfg);                  where()  # wait_followup
    graph.invoke(Command(resume={"indicators": {"attendance_rate": 86, "math_score": 11},
                                 "actions": [{"id": "A1", "status": "done"},
                                             {"id": "A2", "status": "done"}]}), cfg); where()  # followup_lock
    graph.invoke(Command(resume={"action": "close", "comment": "Goals reached"}), cfg); where()

    final = graph.get_state(cfg).values
    print("status:", final["status"], "| agent6 proposed:", final["progress_report"]["proposal"])
    print(len(final["audit"]), "audit entries")
