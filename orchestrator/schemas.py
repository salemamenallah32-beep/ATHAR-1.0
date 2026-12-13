"""NAJDA team contract (PROPOSAL): the exact JSON each agent returns and each human screen sends.

Rules of thumb
- Required fields are enforced. Extra fields are allowed inside nested objects, so nobody is blocked.
- Safety rules live here in code: no diagnostic terms, hypotheses always "unconfirmed",
  no causal claims in follow-up summaries.
- Quality rules (owner / due date / success criterion per action) stay in the plan VALIDATOR on purpose,
  so a missing owner triggers the correction loop instead of a hard failure.

Usage
    from schemas import check, check_input
    clean = check("agent2", agent2_output)          # raises pydantic.ValidationError if invalid
    clean = check_input("plan_lock", request_body)   # same, for human screens
Run `python schemas.py` to export contract.json (JSON Schema, useful for the TypeScript frontend).
"""
import json
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

FORBIDDEN_TERMS = ["dyslexia", "dyscalculia", "autism", "adhd", "disorder", "handicap"]
CAUSAL_PHRASES = ["because of", "caused", "thanks to", "as a result of", "due to the",
                  "led to", "resulted from", "proves that"]

Category = Literal["LEARNING_SUPPORT", "ATTENDANCE_ACCESS", "SOCIAL_WELLBEING", "ACCESSIBILITY"]
Factor = Literal["pedagogical", "accessibility", "school_environment", "transport",
                 "socio_economic", "other"]
Role = Literal["family", "teacher", "staff"]
Confidence = Literal["high", "medium", "low"]
ActionStatus = Literal["planned", "in_progress", "done", "delayed", "not_available", "cancelled"]


def no_diagnosis(text: str, where: str) -> str:
    low = text.lower()
    for w in FORBIDDEN_TERMS:
        if w in low:
            raise ValueError(f"{where}: diagnostic term '{w}' is not allowed")
    return text


class Open(BaseModel):                      # nested objects: required fields enforced, extras kept
    model_config = ConfigDict(extra="allow")


class Output(BaseModel):                    # agent outputs: orchestrator keys (audit, status...) are ignored
    model_config = ConfigDict(extra="ignore")


# ---------- shared ----------
class Indicators(Open):
    attendance_rate: float = Field(ge=0, le=100)    # percent
    math_score: float = Field(ge=0, le=20)          # Tunisian scale /20


# ---------- Agent 1 ----------
class Signal(Open):
    signal: str
    source: str
    evidence: str | None = None


class SituationReport(Open):
    signal_detected: bool
    indicators: Indicators | None = None
    signals: list[Signal] = []
    categories: list[Category] = []

    @model_validator(mode="after")
    def indicators_needed(self):
        if self.signal_detected and self.indicators is None:
            raise ValueError("indicators are required when signal_detected is true")
        return self


class Survey(Open):
    to: Role
    questions: list[str] = Field(min_length=1)

    @model_validator(mode="after")
    def neutral_questions(self):
        for q in self.questions:
            no_diagnosis(q, "survey question")
        return self


class Agent1Output(Output):
    situation_report: SituationReport
    surveys: list[Survey] = []

    @model_validator(mode="after")
    def surveys_needed(self):
        if self.situation_report.signal_detected and not self.surveys:
            raise ValueError("a signal was detected but no surveys were generated")
        return self


# ---------- Agent 2 ----------
class Confirmed(Open):
    factor: Factor
    source: str                                      # who confirmed it, e.g. "family_survey"


class Hypothesis(Open):
    factor: Factor
    reason: str
    status: Literal["unconfirmed"] = "unconfirmed"   # a hypothesis can never be "confirmed"

    @model_validator(mode="after")
    def neutral_reason(self):
        no_diagnosis(self.reason, "hypothesis")
        return self


class BarrierReport(Open):
    confirmed: list[Confirmed] = []
    hypotheses: list[Hypothesis] = []
    unknown: list[str] = []
    missing_info: list[str] = []                     # non-empty => back to Agent 1 for new questions
    contradictions: list[str] = []
    confidence: Confidence | None = None
    schema_ok: bool = True                           # False => Lock 2 shows "manual review"


class Agent2Output(Output):
    barrier_report: BarrierReport


# ---------- Agent 3 and 4 ----------
class Action(Open):
    id: str
    what: str
    owner: str | None = None                         # validator checks these three
    due: str | None = None
    success_criteria: str | None = None

    @model_validator(mode="after")
    def neutral_text(self):
        no_diagnosis(self.what, "plan action")
        return self


class Plan(Open):
    objectives: list[str] = []
    actions: list[Action] = Field(min_length=1)


class Agent3Output(Output):
    plan: Plan


class Match(Open):
    resource_id: str                                 # must exist in the validated catalogue
    name: str
    why: str | None = None
    access_conditions: str | None = None
    contact: str | None = None


class Agent4Output(Output):
    matches: list[Match] = []
    unmet_needs: list[str] = []                      # needs with no validated resource

    @model_validator(mode="after")
    def something_to_say(self):
        if not self.matches and not self.unmet_needs:
            raise ValueError("return matches, or list the uncovered needs in unmet_needs")
        return self


# ---------- Validator ----------
class Validation(Open):
    passed: bool
    issues: list[str] = []

    @model_validator(mode="after")
    def consistent(self):
        if not self.passed and not self.issues:
            raise ValueError("a failed validation must list its issues")
        if self.passed and self.issues:
            raise ValueError("a passed validation cannot list issues")
        return self


class ValidatorOutput(Output):
    validation: Validation


# ---------- Agent 6 ----------
class ProgressReport(Open):
    attendance_change: float
    math_change: float
    actions_done: str                                # e.g. "2/3"
    proposal: Literal["maintain", "adapt", "reassess", "close"]
    summary: str

    @model_validator(mode="after")
    def no_causal_claims(self):
        low = self.summary.lower()
        for p in CAUSAL_PHRASES:
            if p in low:
                raise ValueError(f"summary must not claim causation (found '{p}')")
        return self


class Agent6Output(Output):
    progress_report: ProgressReport


# ---------- human inputs (what each paused screen sends back) ----------
class SurveyDecision(Open):                          # survey_lock
    action: Literal["approve", "edit", "reject"]
    surveys: list[Survey] | None = None
    comment: str | None = None

    @model_validator(mode="after")
    def edit_needs_surveys(self):
        if self.action == "edit" and not self.surveys:
            raise ValueError("action 'edit' must include the edited surveys")
        return self


class SurveyResponses(BaseModel):                    # wait_responses (any subset; "I don't know" is an answer)
    model_config = ConfigDict(extra="ignore")
    family: Any = None
    teacher: Any = None
    staff: Any = None


class CauseDecision(Open):                           # cause_lock
    action: Literal["validate", "correct", "request_more"]
    barrier_report: BarrierReport | None = None
    comment: str | None = None

    @model_validator(mode="after")
    def correct_needs_report(self):
        if self.action == "correct" and self.barrier_report is None:
            raise ValueError("action 'correct' must include barrier_report")
        return self


class PlanDecision(Open):                            # plan_lock
    action: Literal["approve", "modify", "reject"]
    plan: Plan | None = None
    comment: str | None = None

    @model_validator(mode="after")
    def modify_needs_plan(self):
        if self.action == "modify" and self.plan is None:
            raise ValueError("action 'modify' must include the edited plan")
        return self


class ActionUpdate(Open):
    id: str
    status: ActionStatus


class FollowupData(Open):                            # wait_followup
    indicators: Indicators
    actions: list[ActionUpdate] = []
    new_signals: list[str] = []


class FollowupDecision(Open):                        # followup_lock
    action: Literal["maintain", "adapt", "reassess", "close"]
    comment: str | None = None


OUTPUT_MODELS = {"agent1": Agent1Output, "agent2": Agent2Output, "agent3": Agent3Output,
                 "agent4": Agent4Output, "validator": ValidatorOutput, "agent6": Agent6Output}
INPUT_MODELS = {"survey_lock": SurveyDecision, "wait_responses": SurveyResponses,
                "cause_lock": CauseDecision, "plan_lock": PlanDecision,
                "wait_followup": FollowupData, "followup_lock": FollowupDecision}


def check(agent: str, output: dict) -> dict:
    """Validate an agent's return value. Returns only the contract keys; raises ValidationError."""
    return OUTPUT_MODELS[agent].model_validate(output).model_dump(exclude_none=True)


def check_input(paused_at: str, payload: dict) -> dict:
    """Validate what a human screen sends when resuming the graph at `paused_at`."""
    return INPUT_MODELS[paused_at].model_validate(payload).model_dump(exclude_none=True)


if __name__ == "__main__":
    contract = {"outputs": {k: m.model_json_schema() for k, m in OUTPUT_MODELS.items()},
                "inputs": {k: m.model_json_schema() for k, m in INPUT_MODELS.items()}}
    with open("contract.json", "w", encoding="utf-8") as f:
        json.dump(contract, f, indent=2)
    print("wrote contract.json")
