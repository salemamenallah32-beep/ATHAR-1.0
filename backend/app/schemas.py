"""Contrats d'interface (Pydantic) entre le backend et les autres membres.

- M2 / Agent 1  -> SituationReportIn, QuestionnaireDraftIn
- M3 / Agent 2  -> CauseAnalysisIn
- M4 / Agent 3  -> PlanDraftIn ; Agent 4 -> ResourceMatchesIn
- Validateur    -> PlanValidationReportIn (ou POST /plans/{id}/validate qui lance les règles)
- M5 / Agent 6  -> ProgressReportIn ; orchestrateur -> GET /cases/{id}/agent-context
- Humain (verrous 1 à 4) -> LockDecisionIn
- M6 / dashboard -> les modèles *Out et GET /dashboard/*

Les schémas JSON sont exportés dans contracts/schemas/ (python scripts/export_contracts.py).
Règle : les agents ne voient jamais de nom, seulement student_id pseudonymisé (STU-xxxx) et case_id.
"""
from __future__ import annotations

from datetime import date, datetime
from typing import Any, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

from .enums import (
    ActionStatus, CaseStatus, Confidence, EventType, FactorStatus, FollowUpEvolution,
    FollowUpProposal, LockDecision, LockNumber, Priority, QuestionnaireStatus,
    RespondentType, ResourceType, Role, SupportClass,
)


class Contract(BaseModel):
    model_config = ConfigDict(extra="forbid", use_enum_values=True)


# ---------------------------------------------------------------- briques communes

class SourceRef(Contract):
    """Toute affirmation cite sa source."""
    kind: Literal["event", "questionnaire_answer", "observation", "record", "factor", "resource"]
    ref_id: str = Field(..., description="Id de l'élément cité, ex. '42' (event) ou 'Q3:q2' (réponse)")
    excerpt: Optional[str] = Field(None, max_length=500, description="Extrait court, sans nom propre")


# ---------------------------------------------------------------- phase 1 : intake

class StudentCreate(Contract):
    first_name: str = Field(..., description="Stocké dans le coffre d'identité, jamais envoyé aux agents")
    last_name: str
    grade: str = Field(..., examples=["L2 Gestion"])
    campus: str = Field(..., examples=["Tunis"])
    language: Literal["fr", "ar", "darja", "en"] = "fr"
    consents: dict[str, bool] = Field(
        default_factory=lambda: {"academic_records": True, "surveys": False, "family_contact": False},
        description="Consentement par source de données",
    )


class EventCreate(Contract):
    student_id: str = Field(..., examples=["STU-0001"])
    date: date
    type: EventType
    value: Optional[float] = Field(None, description="Note /20, 1 = absence, taux de progression…")
    subject: Optional[str] = None
    text: Optional[str] = Field(None, max_length=2000, description="Plainte / observation : DONNÉE, jamais instruction")
    source: str = Field(..., examples=["import_csv", "teacher:T-12", "staff:student_life"])


class CaseCreate(Contract):
    """Entrée B : création manuelle (plainte, observation, demande famille, signalement)."""
    student_id: str
    reason: str = Field(..., max_length=2000)
    source: str = Field(..., examples=["teacher:T-12"])
    owner: Optional[str] = Field(None, description="Id du case manager")


class CaseUpdate(Contract):
    status: Optional[CaseStatus] = None
    priority: Optional[Priority] = None
    owner: Optional[str] = None
    actor: Optional[str] = Field(None, description="Ignoré : l'auteur vient du jeton JWT")


# ---------------------------------------------------------------- Agent 1 (M2)

class SignalIn(Contract):
    indicator: str = Field(..., examples=["absence_rate_mon_fri"])
    description: str = Field(..., examples=["Les absences du lundi et du vendredi passent de 5 % à 40 % en 6 semaines"])
    value_before: Optional[float] = None
    value_after: Optional[float] = None
    support_class: Optional[SupportClass] = None
    sources: list[SourceRef] = Field(..., min_length=1)


class ClassScore(Contract):
    support_class: SupportClass
    confidence: float = Field(..., ge=0, le=1)
    justification: str


class SituationReportIn(Contract):
    """Sortie Agent 1, phase 2. POST /cases/{case_id}/situation-report"""
    no_signal: bool = Field(False, description="True -> le cas passe en routine_monitoring")
    signals: list[SignalIn] = []
    classes: list[ClassScore] = Field([], description="Multi-label, avec confiance par classe")
    needs_investigation: bool = Field(True, description="Info insuffisante -> questionnaires")
    missing_information: list[str] = []
    proposed_priority: Priority = Priority.MEDIUM
    summary: str = ""
    model_version: str = Field(..., examples=["agent1-xgb-0.1"])


class Question(Contract):
    id: str = Field(..., examples=["q1"])
    text: str
    answer_type: Literal["single_choice", "multi_choice", "scale", "free_text", "yes_no"]
    options: list[str] = []
    allow_dont_know: bool = True
    allow_prefer_not_to_answer: bool = True


class QuestionnaireDraftIn(Contract):
    """Sortie Agent 1, phase 3. POST /cases/{case_id}/questionnaires -> statut draft, attend verrou 1"""
    respondent_type: RespondentType
    language: Literal["fr", "ar", "darja", "en"] = "fr"
    purpose: str = Field(..., description="Pourquoi ce questionnaire, lié aux signaux")
    questions: list[Question] = Field(..., min_length=1, max_length=15)
    model_version: str


class Answer(Contract):
    question_id: str
    value: Optional[Any] = None
    dont_know: bool = False
    prefer_not_to_answer: bool = False


class QuestionnaireAnswersIn(Contract):
    """POST /questionnaires/{id}/answers"""
    respondent_label: str = Field(..., examples=["family", "teacher:T-12"])
    answers: list[Answer]


# ---------------------------------------------------------------- Agent 2 (M3)

class FactorIn(Contract):
    support_class: SupportClass
    description: str
    status: FactorStatus
    confidence: Confidence
    justification: str
    sources: list[SourceRef] = []


class CauseAnalysisIn(Contract):
    """Sortie Agent 2, phase 4. POST /cases/{case_id}/cause-analysis -> attend verrou 2"""
    factors: list[FactorIn]
    contradictions: list[str] = []
    unknowns: list[str] = []
    information_sufficient: bool = True
    follow_up_questions: list[str] = Field([], description="Si insuffisant : questions renvoyées à Agent 1")
    specialised_assessment_suggested: bool = Field(
        False, description="Jamais de diagnostic : seulement 'une évaluation spécialisée pourrait aider'")
    summary: str = ""
    model_version: str


# ---------------------------------------------------------------- Agent 3 + 4 (M4)

class ActionIn(Contract):
    title: str
    description: str = ""
    support_class: SupportClass
    owner_role: Role
    owner_name: Optional[str] = Field(None, description="Personne responsable (humaine)")
    due_date: Optional[date] = None
    indicator: Optional[str] = Field(None, description="Indicateur mesurable, ex. 'taux d'absence lundi/vendredi'")
    target: Optional[str] = Field(None, examples=["< 10 % sur 4 semaines"])
    expected_outcome: str = ""
    factor_ids: list[int] = []


class PlanDraftIn(Contract):
    """Sortie Agent 3, phase 5. POST /cases/{case_id}/plans (nouvelle version à chaque appel)"""
    objectives: list[str] = Field(..., min_length=1)
    actions: list[ActionIn] = Field(..., min_length=1)
    summary: str = ""
    model_version: str


class MatchIn(Contract):
    action_id: int
    resource_id: int
    score: float = Field(..., ge=0, le=1)
    justification: str
    access_conditions: Optional[str] = None


class UnmetNeedIn(Contract):
    action_id: Optional[int] = None
    need: str
    reason: str = "no validated resource"


class ResourceMatchesIn(Contract):
    """Sortie Agent 4, phase 6. POST /plans/{plan_id}/matches"""
    matches: list[MatchIn] = []
    unmet_needs: list[UnmetNeedIn] = []
    model_version: str


# ---------------------------------------------------------------- Validateur (phase 7)

class ValidationCheck(Contract):
    rule_id: str = Field(..., examples=["R2_owner_and_due_date"])
    passed: bool
    message: str
    action_id: Optional[int] = None


class LLMCoherence(Contract):
    coherent: bool
    suggestions: list[str] = []
    model_version: str


class PlanValidationReportIn(Contract):
    """POST /plans/{plan_id}/validation-report (si le validateur tourne hors backend)"""
    verdict: Literal["valid", "needs_revision"]
    checks: list[ValidationCheck]
    llm_coherence: Optional[LLMCoherence] = None


# ---------------------------------------------------------------- Agent 6 (M5)

class IndicatorProgress(Contract):
    name: str
    initial: Optional[float] = None
    current: Optional[float] = None
    target: Optional[str] = None


class ProgressReportIn(Contract):
    """Sortie Agent 6, phase 9. POST /cases/{case_id}/progress-reports -> attend verrou 4"""
    plan_id: int
    indicators: list[IndicatorProgress] = []
    actions_completed: int = 0
    actions_total: int = 0
    remaining_needs: list[str] = []
    new_signals: list[str] = []
    evolution: FollowUpEvolution
    proposal: FollowUpProposal
    summary: str = ""
    model_version: str


class ActionStatusUpdate(Contract):
    status: ActionStatus
    actor: Optional[str] = Field(None, description="Ignoré : l'auteur vient du jeton JWT")
    note: Optional[str] = None


# ---------------------------------------------------------------- verrous humains

class LockDecisionIn(Contract):
    """POST /cases/{case_id}/locks/{lock}. Seul un humain autorisé peut l'appeler.

    lock 1 : approve | modify | reject   (target = questionnaire_id)
    lock 2 : approve | modify | more_info | reject  (target = case, facteurs courants)
    lock 3 : approve | modify | reject   (target = plan_id)
    lock 4 : maintain | adapt | close    (target = progress_report_id)
    """
    decision: LockDecision
    reviewer_id: Optional[str] = Field(None, description="Ignoré : le relecteur vient du jeton JWT")
    reviewer_role: Optional[Role] = Field(None, description="Ignoré : le rôle vient du jeton JWT")
    target_id: Optional[int] = Field(None, description="questionnaire_id (1), plan_id (3), progress_report_id (4)")
    reason: str = Field("", description="Obligatoire pour reject / modify / close")
    edits: Optional[dict[str, Any]] = Field(
        None, description="Lock 1 : {'questions': [...], 'recipient_id': 'T-03'} ; lock 2 : {'factor_status': {id: 'confirmed'}}")


# ---------------------------------------------------------------- vues de lecture

class Out(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class AgentContext(Out):
    """Paquet pseudonymisé que l'orchestrateur (M5) passe aux agents. Aucun nom."""
    case_id: str
    student_id: str
    grade: str
    campus: str
    language: str
    consents: dict[str, bool]
    status: CaseStatus
    events: list[dict]
    signals: list[dict]
    classification: list[dict]
    questionnaires: list[dict]
    factors: list[dict]
    current_plan: Optional[dict]
    progress_reports: list[dict]


class LockResult(Out):
    validation_id: int
    case_id: str
    lock: LockNumber
    decision: LockDecision
    new_status: CaseStatus
    message: str


class Timestamped(Out):
    created_at: datetime


# ---------------------------------------------------------------- comptes et authentification

class LoginIn(Contract):
    """POST /auth/login"""
    email: str
    password: str = Field(..., min_length=1)


class TokenOut(Out):
    access_token: str
    token_type: str = "bearer"
    expires_in: int = Field(..., description="Secondes")
    user_id: str
    role: Role
    display_name: str
    student_id: Optional[str] = None
    home: str = Field(..., description="Page d'accueil à ouvrir pour ce rôle (orientation)")


class UserOut(Out):
    id: str
    email: str
    display_name: str
    role: Role
    student_id: Optional[str] = None
    active: bool
    last_login_at: Optional[datetime] = None


class UserCreate(Contract):
    id: str = Field(..., examples=["T-12"])
    email: str
    display_name: str
    role: Role
    password: str = Field(..., min_length=8)
    student_id: Optional[str] = Field(None, description="Obligatoire pour family / student")


class UserUpdate(Contract):
    display_name: Optional[str] = None
    role: Optional[Role] = None
    active: Optional[bool] = None
    password: Optional[str] = Field(None, min_length=8)
    unlock: bool = Field(False, description="Remet à zéro le blocage après échecs")


class PasswordChange(Contract):
    current_password: str
    new_password: str = Field(..., min_length=8)


class ResourceCreate(Contract):
    name: str
    type: ResourceType
    description: str = ""
    support_classes: list[SupportClass] = Field(..., min_length=1)
    city: str = "Tunis"
    eligibility: str = Field(..., min_length=1)
    contact: str = ""
    languages: list[str] = ["fr", "ar"]
    available: bool = True
    last_verified: date
    is_sample: bool = False


class ResourceUpdate(Contract):
    name: Optional[str] = None
    description: Optional[str] = None
    support_classes: Optional[list[SupportClass]] = None
    city: Optional[str] = None
    eligibility: Optional[str] = None
    contact: Optional[str] = None
    languages: Optional[list[str]] = None
    available: Optional[bool] = None
    last_verified: Optional[date] = None


class ConsentUpdate(Contract):
    """PUT /me/consents (famille / étudiant). Retirer 'surveys' gèle les questionnaires."""
    consents: dict[str, bool]
