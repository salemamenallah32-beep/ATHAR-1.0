"""Tables SQLModel (SQLite en dev). Les champs JSON stockent les listes imbriquées."""
from __future__ import annotations

from datetime import date, datetime, timezone
from typing import Any, Optional

from sqlalchemy import JSON, Column
from sqlmodel import Field, SQLModel

from .enums import (
    ActionStatus, CaseStatus, Confidence, EventType, FactorStatus, LockDecision,
    PlanStatus, Priority, QuestionnaireStatus, RespondentType, ResourceType, Role, SupportClass,
)


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def json_col(default=list):
    return Field(default_factory=default, sa_column=Column(JSON, nullable=False))


# ------------------------------------------------------------------ identité (coffre séparé)

class StudentIdentity(SQLModel, table=True):
    """Seul endroit où vit le nom. Jamais exposé aux agents ni à l'API agents."""
    __tablename__ = "student_identity"
    student_id: str = Field(primary_key=True, foreign_key="student.id")
    first_name: str
    last_name: str


class Student(SQLModel, table=True):
    id: str = Field(primary_key=True, description="Pseudonyme STU-0001")
    grade: str
    campus: str
    language: str = "fr"
    consents: dict = json_col(dict)
    created_at: datetime = Field(default_factory=utcnow)


class Event(SQLModel, table=True):
    """Donnée brute (absence, note, plainte, observation…)."""
    id: Optional[int] = Field(default=None, primary_key=True)
    student_id: str = Field(foreign_key="student.id", index=True)
    date: date
    type: EventType
    value: Optional[float] = None
    subject: Optional[str] = None
    text: Optional[str] = None
    source: str
    created_at: datetime = Field(default_factory=utcnow)


# ------------------------------------------------------------------ cas

class Case(SQLModel, table=True):
    id: str = Field(primary_key=True, description="CASE-2026-001")
    student_id: str = Field(foreign_key="student.id", index=True)
    status: CaseStatus = CaseStatus.NEW
    priority: Priority = Priority.MEDIUM
    support_classes: list = json_col()       # ["attendance_access", ...]
    classification: list = json_col()        # [{support_class, confidence, justification}]
    missing_information: list = json_col()
    needs_investigation: bool = False
    summary: str = ""
    opening_reason: str = ""
    opening_source: str = ""
    owner: Optional[str] = None
    survey_rounds: int = 0
    created_at: datetime = Field(default_factory=utcnow)
    updated_at: datetime = Field(default_factory=utcnow)
    closed_at: Optional[datetime] = None
    closure_reason: Optional[str] = None


class Signal(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    case_id: str = Field(foreign_key="case.id", index=True)
    indicator: str
    description: str
    value_before: Optional[float] = None
    value_after: Optional[float] = None
    support_class: Optional[SupportClass] = None
    sources: list = json_col()
    model_version: str = ""
    created_at: datetime = Field(default_factory=utcnow)


class Questionnaire(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    case_id: str = Field(foreign_key="case.id", index=True)
    respondent_type: RespondentType
    language: str = "fr"
    purpose: str = ""
    questions: list = json_col()
    answers: list = json_col()
    respondent_label: Optional[str] = None
    recipient_id: Optional[str] = Field(default=None, description="User.id du destinataire (fixé au verrou 1)")
    status: QuestionnaireStatus = QuestionnaireStatus.DRAFT
    model_version: str = ""
    created_at: datetime = Field(default_factory=utcnow)
    sent_at: Optional[datetime] = None
    answered_at: Optional[datetime] = None


class Factor(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    case_id: str = Field(foreign_key="case.id", index=True)
    support_class: SupportClass
    description: str
    status: FactorStatus
    confidence: Confidence
    justification: str = ""
    sources: list = json_col()
    validated: bool = False          # verrou 2
    active: bool = True              # False si remplacé par une nouvelle analyse
    model_version: str = ""
    created_at: datetime = Field(default_factory=utcnow)


class CauseAnalysis(SQLModel, table=True):
    """Métadonnées de l'analyse Agent 2 (les facteurs sont dans Factor)."""
    __tablename__ = "cause_analysis"
    id: Optional[int] = Field(default=None, primary_key=True)
    case_id: str = Field(foreign_key="case.id", index=True)
    contradictions: list = json_col()
    unknowns: list = json_col()
    follow_up_questions: list = json_col()
    information_sufficient: bool = True
    specialised_assessment_suggested: bool = False
    summary: str = ""
    model_version: str = ""
    created_at: datetime = Field(default_factory=utcnow)


class Plan(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    case_id: str = Field(foreign_key="case.id", index=True)
    version: int = 1
    status: PlanStatus = PlanStatus.DRAFT
    objectives: list = json_col()
    summary: str = ""
    validation_report: dict = json_col(dict)
    correction_loops: int = 0
    model_version: str = ""
    created_at: datetime = Field(default_factory=utcnow)
    approved_at: Optional[datetime] = None


class Action(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    plan_id: int = Field(foreign_key="plan.id", index=True)
    title: str
    description: str = ""
    support_class: SupportClass
    owner_role: Role
    owner_name: Optional[str] = None
    due_date: Optional[date] = None
    indicator: Optional[str] = None
    target: Optional[str] = None
    expected_outcome: str = ""
    factor_ids: list = json_col()
    status: ActionStatus = ActionStatus.NOT_STARTED
    updated_at: datetime = Field(default_factory=utcnow)


class Resource(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str
    type: ResourceType
    description: str = ""
    support_classes: list = json_col()
    city: str = "Tunis"
    eligibility: str = ""
    contact: str = ""
    languages: list = json_col()
    available: bool = True
    last_verified: date
    is_sample: bool = True  # données d'exemple, pas un vrai partenaire


class Match(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    plan_id: int = Field(foreign_key="plan.id", index=True)
    action_id: Optional[int] = Field(default=None, foreign_key="action.id")
    resource_id: Optional[int] = Field(default=None, foreign_key="resource.id")
    score: Optional[float] = None
    justification: str = ""
    access_conditions: Optional[str] = None
    unmet_need: Optional[str] = None  # rempli si aucune ressource validée
    model_version: str = ""
    created_at: datetime = Field(default_factory=utcnow)


class ProgressReport(SQLModel, table=True):
    __tablename__ = "progress_report"
    id: Optional[int] = Field(default=None, primary_key=True)
    case_id: str = Field(foreign_key="case.id", index=True)
    plan_id: int = Field(foreign_key="plan.id")
    indicators: list = json_col()
    actions_completed: int = 0
    actions_total: int = 0
    remaining_needs: list = json_col()
    new_signals: list = json_col()
    evolution: str
    proposal: str
    summary: str = ""
    model_version: str = ""
    created_at: datetime = Field(default_factory=utcnow)


# ------------------------------------------------------------------ comptes

class User(SQLModel, table=True):
    """Compte d'accès. Le mot de passe n'est jamais stocké en clair (bcrypt)."""
    id: str = Field(primary_key=True, description="CM-01, T-03, SS-02, FAM-0002, AGENT-1…")
    email: str = Field(unique=True, index=True)
    display_name: str
    role: Role
    password_hash: str
    student_id: Optional[str] = Field(default=None, foreign_key="student.id",
                                      description="Pour family / student : l'étudiant concerné")
    active: bool = True
    failed_attempts: int = 0
    locked_until: Optional[datetime] = None
    last_login_at: Optional[datetime] = None
    created_at: datetime = Field(default_factory=utcnow)


# ------------------------------------------------------------------ verrous et audit

class HumanValidation(SQLModel, table=True):
    """Une décision humaine à l'un des 4 verrous."""
    __tablename__ = "human_validation"
    id: Optional[int] = Field(default=None, primary_key=True)
    case_id: str = Field(foreign_key="case.id", index=True)
    lock: int
    decision: LockDecision
    reviewer_id: str
    reviewer_role: Role
    target_type: str
    target_id: Optional[int] = None
    reason: str = ""
    edits: dict = json_col(dict)
    created_at: datetime = Field(default_factory=utcnow)


class AuditLog(SQLModel, table=True):
    """Journal append-only : qui, quoi, quand, quelle version de modèle."""
    __tablename__ = "audit_log"
    id: Optional[int] = Field(default=None, primary_key=True)
    at: datetime = Field(default_factory=utcnow, index=True)
    actor: str
    actor_type: str  # human | agent | system
    action: str
    case_id: Optional[str] = Field(default=None, index=True)
    details: dict = json_col(dict)
    model_version: Optional[str] = None
