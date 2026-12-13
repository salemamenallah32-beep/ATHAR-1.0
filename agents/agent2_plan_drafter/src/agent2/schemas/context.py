"""Input schemas - matches backend's agent-context API response exactly."""
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class Event(BaseModel):
    """School event (absence, grade, observation, etc.)."""
    model_config = ConfigDict(extra="forbid")

    type: Literal["absence", "grade", "teacher_observation", "staff_report", "family_request"]
    id: int | str
    date: str
    value: float | None = None
    subject: str | None = None
    text: str | None = None
    source: str


class SignalSource(BaseModel):
    """Source reference within a signal."""
    model_config = ConfigDict(extra="forbid")

    kind: Literal["event", "record"]
    ref_id: str
    excerpt: str | None = None


class Signal(BaseModel):
    """Detected signal from Agent 1."""
    model_config = ConfigDict(extra="forbid")

    id: int
    indicator: str
    description: str
    value_before: float | None = None
    value_after: float | None = None
    support_class: Literal["learning", "attendance_access", "social_wellbeing", "accessibility"]
    sources: list[SignalSource] = Field(default_factory=list)
    model_version: str


class ClassificationItem(BaseModel):
    """Classification from Agent 1."""
    model_config = ConfigDict(extra="forbid")

    support_class: Literal["learning", "attendance_access", "social_wellbeing", "accessibility"]
    confidence: float
    justification: str


class QuestionnaireQA(BaseModel):
    """Question-answer pair for input."""
    model_config = ConfigDict(extra="forbid")

    ref_id: str
    question: str
    answer: str | None = None
    dont_know: bool = False
    prefer_not_to_answer: bool = False


class Questionnaire(BaseModel):
    """Questionnaire with answers."""
    model_config = ConfigDict(extra="forbid")

    id: int
    respondent_type: Literal["family", "teacher", "support_staff", "student"]
    purpose: str | None = None
    qa: list[QuestionnaireQA] = Field(default_factory=list)


class PreviousFactor(BaseModel):
    """Previously identified factor."""
    model_config = ConfigDict(extra="forbid")

    id: str
    support_class: str
    description: str
    status: str
    confidence: str


class AgentContext(BaseModel):
    """Full agent-context from backend GET /cases/{id}/agent-context."""
    model_config = ConfigDict(extra="forbid")

    case_id: str
    student_id: str
    grade: str
    campus: str
    language: str
    consents: dict[str, bool]
    status: Literal[
        "new_case",
        "routine_monitoring",
        "needs_investigation",
        "survey_pending_approval",
        "surveys_sent",
        "incomplete_responses",
        "responses_complete",
        "cause_analysis_pending",
        "planning",
        "plan_pending_approval",
        "active",
        "follow_up_review",
        "closed",
    ]
    events: list[Event]
    signals: list[Signal]
    classification: list[ClassificationItem]
    questionnaires: list[Questionnaire]
    factors: list[PreviousFactor]
    current_plan: dict[str, Any] | None
    progress_reports: list[dict[str, Any]]


class BuildPayload(BaseModel):
    """Minimized payload sent to LLM (output of build_payload)."""
    model_config = ConfigDict(extra="forbid")

    student_id: str
    grade: str | None = None
    campus: str | None = None
    language: str | None = None
    consents: dict[str, bool] = Field(default_factory=dict)
    signals: list[Signal] = Field(default_factory=list)
    classification: list[ClassificationItem] = Field(default_factory=list)
    events: list[Event] = Field(default_factory=list)
    questionnaires: list[Questionnaire] = Field(default_factory=list)
    previous_factors: list[PreviousFactor] = Field(default_factory=list)


WEEKS_WINDOW = 12


def build_payload(ctx: dict[str, Any]) -> dict[str, Any]:
    """Reduce agent-context to what Agent 2 needs (data minimization)."""
    from datetime import date, timedelta

    since = (date.today() - timedelta(weeks=WEEKS_WINDOW)).isoformat()
    questionnaires = []
    for q in ctx.get("questionnaires", []):
        # Handle both old format (with status/questions/answers) and new format (with qa)
        qa = []
        if "qa" in q:
            # New format: qa is already a list of QuestionnaireQA
            for qa_item in q["qa"]:
                ref_id = qa_item.get(
                    "ref_id", f"Q{q['id']}:{qa_item.get('question_id', 'unknown')}"
                )
                qa.append({
                    "ref_id": ref_id,
                    "question": qa_item.get("question", ""),
                    "answer": qa_item.get("answer"),
                    "dont_know": qa_item.get("dont_know", False),
                    "prefer_not_to_answer": qa_item.get("prefer_not_to_answer", False),
                })
        else:
            # Old format: build from questions and answers
            if q.get("status") != "answered":
                continue
            answers = {a["question_id"]: a for a in q.get("answers", [])}
            for qu in q.get("questions", []):
                a = answers.get(qu["id"], {})
                dk = a.get("dont_know")
                pnta = a.get("prefer_not_to_answer")
                answer_val = None if (dk or pnta) else a.get("value")
                qa.append({
                    "ref_id": f"Q{q['id']}:{qu['id']}",
                    "question": qu["text"],
                    "answer": answer_val,
                    "dont_know": bool(dk),
                    "prefer_not_to_answer": bool(pnta),
                })
        if qa:  # Only add if there are Q/A pairs
            questionnaires.append({
                "id": q["id"],
                "respondent_type": q["respondent_type"],
                "purpose": q.get("purpose"),
                "qa": qa,
            })
    return {
        "student_id": ctx["student_id"],
        "grade": ctx.get("grade"),
        "campus": ctx.get("campus"),
        "language": ctx.get("language"),
        "consents": ctx.get("consents", {}),
        "signals": ctx.get("signals", []),
        "classification": ctx.get("classification", []),
        "events": [e for e in ctx.get("events", []) if e["date"] >= since],
        "questionnaires": questionnaires,
        "previous_factors": [f for f in ctx.get("factors", []) if f.get("active")],
    }