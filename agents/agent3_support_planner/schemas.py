
from typing import Literal

from pydantic import BaseModel, Field


# ============================================================
# 1. INPUT SCHEMAS — DATA RECEIVED FROM AGENT 2
# ============================================================

class StudentSupportProfile(BaseModel):
    school_level: str

    # Domains in which the student may need support
    support_categories: list[str] = Field(default_factory=list)

    # Signals detected by the ML model
    observed_signals: list[str] = Field(default_factory=list)

    # ML triage result: this is NOT a medical diagnosis
    review_category: Literal[
        "ROUTINE_MONITORING",
        "NEEDS_FURTHER_REVIEW"
    ]

    risk_score: float | None = Field(
        default=None,
        ge=0.0,
        le=1.0
    )


class ConfirmedFactor(BaseModel):
    factor_id: str
    factor: str

    # Where the information came from
    source: str

    # Evidence supporting the factor
    evidence: str


class StudentNeed(BaseModel):
    need_id: str
    need: str

    # Factor explaining the need
    linked_factor: str


class ExistingSupport(BaseModel):
    support_id: str
    support: str
    responsible_role: str | None = None
    status: Literal[
        "ACTIVE",
        "COMPLETED",
        "PLANNED",
        "UNKNOWN"
    ] = "UNKNOWN"


class SupportPlannerInput(BaseModel):
    case_id: str

    student_support_profile: StudentSupportProfile

    confirmed_factors: list[ConfirmedFactor] = Field(
        default_factory=list
    )

    student_needs: list[StudentNeed] = Field(
        default_factory=list
    )

    existing_support: list[ExistingSupport] = Field(
        default_factory=list
    )

    constraints: list[str] = Field(
        default_factory=list
    )

    unknown_information: list[str] = Field(
        default_factory=list
    )


# ============================================================
# 2. OUTPUT SCHEMAS — GENERATED SUPPORT PLAN
# ============================================================

class SupportObjective(BaseModel):
    objective_id: str
    objective: str

    linked_need: str

    indicator: str
    target: str


class SupportAction(BaseModel):
    action_id: str

    linked_need: str

    action: str

    responsible_role: str

    priority: Literal[
        "HIGH",
        "MEDIUM",
        "LOW"
    ]

    frequency: str

    expected_outcome: str

    progress_indicator: str

    resource_search_required: bool = True

    human_verification_required: bool = True


# ============================================================
# 3. REFERRAL RECOMMENDATIONS — AGENT 3 TO AGENT 4
# ============================================================

class ReferralRecommendation(BaseModel):
    referral_id: str

    linked_need: str

    referral_type: str

    reason: str

    recommended_expert_domain: str

    recommendation_status: Literal[
        "PROPOSED",
        "PENDING_HUMAN_REVIEW"
    ] = "PROPOSED"

    human_approval_required: bool = True


# ============================================================
# 4. EXPERT MATCHING REQUIREMENTS — AGENT 4 INTERFACE
# ============================================================

class ExpertMatchingRequirement(BaseModel):
    requirement_id: str

    linked_referral: str

    expert_domain: str

    required_qualifications: list[str] = Field(
        default_factory=list
    )

    availability_required: bool = True

    matching_status: Literal[
        "PENDING",
        "MATCHED",
        "NO_MATCH_FOUND"
    ] = "PENDING"


# ============================================================
# 5. FOLLOW-UP ROADMAP
# ============================================================

class RoadmapStep(BaseModel):
    step_id: str

    phase: str

    action: str

    responsible_role: str

    completion_criteria: str

    status: Literal[
        "PLANNED",
        "IN_PROGRESS",
        "COMPLETED"
    ] = "PLANNED"


class FollowUpRoadmap(BaseModel):
    steps: list[RoadmapStep] = Field(
        default_factory=list
    )


# ============================================================
# 6. MONITORING RECOMMENDATIONS
# ============================================================

class MonitoringRecommendations(BaseModel):
    review_frequency: str

    indicators: list[str] = Field(
        default_factory=list
    )

    reevaluation_conditions: list[str] = Field(
        default_factory=list
    )


# ============================================================
# 7. HUMAN REVIEW
# ============================================================

class HumanReview(BaseModel):
    required: bool = True

    status: Literal[
        "PENDING_APPROVAL",
        "APPROVED",
        "REJECTED"
    ] = "PENDING_APPROVAL"

    reviewer_role: str = "AUTHORIZED_SCHOOL_PROFESSIONAL"


# ============================================================
# 8. FINAL SUPPORT PLAN
# ============================================================

class SupportPlan(BaseModel):
    case_id: str

    plan_id: str

    plan_status: Literal[
        "DRAFT"
    ] = "DRAFT"

    plan_summary: str

    objectives: list[SupportObjective] = Field(
        default_factory=list
    )

    support_actions: list[SupportAction] = Field(
        default_factory=list
    )

    referral_recommendations: list[ReferralRecommendation] = Field(
        default_factory=list
    )

    expert_matching_requirements: list[ExpertMatchingRequirement] = Field(
        default_factory=list
    )

    follow_up_roadmap: FollowUpRoadmap

    monitoring_recommendations: MonitoringRecommendations

    human_review: HumanReview
