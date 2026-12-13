
from typing import Literal
from pydantic import BaseModel, Field


# ============================================================
# 1. RESOURCE CATEGORIES
# ============================================================

ResourceType = Literal[
    "PROFESSIONAL",
    "ORGANIZATION",
    "PUBLIC_SERVICE",
    "ASSOCIATION",
    "INTERNATIONAL_ORGANIZATION",
    "EDUCATIONAL_RESOURCE",
]


ExpertDomain = Literal[
    "SCHOOL_HEALTH",
    "MEDICAL_SUPPORT",
    "PSYCHOLOGICAL_SUPPORT",
    "SOCIAL_SUPPORT",
    "LEARNING_SUPPORT",
    "SPEECH_LANGUAGE_THERAPY",
    "CHILD_PSYCHIATRY",
    "DISABILITY_SUPPORT",
    "EDUCATIONAL_INCLUSION",
    "FAMILY_SUPPORT",
    "GENERAL_SUPPORT",
]


# ============================================================
# 2. QUALIFICATIONS
# ============================================================

class ExpertQualification(BaseModel):

    qualification: str

    verification_status: Literal[
        "VERIFIED",
        "PENDING_VERIFICATION",
        "NOT_VERIFIED",
    ]


# ============================================================
# 3. AVAILABILITY
# ============================================================

class ExpertAvailability(BaseModel):

    availability_status: Literal[
        "AVAILABLE",
        "LIMITED",
        "UNAVAILABLE",
        "UNKNOWN",
    ]

    available_slots: list[str] = Field(
        default_factory=list
    )


# ============================================================
# 4. MULTIDISCIPLINARY RESOURCE
# ============================================================

class ExpertResource(BaseModel):

    resource_id: str

    resource_name: str

    resource_type: ResourceType

    expert_domain: ExpertDomain

    qualifications: list[ExpertQualification] = Field(
        default_factory=list
    )

    location: str | None = None

    governorate: str | None = None

    service_modality: Literal[
        "IN_PERSON",
        "ONLINE",
        "HYBRID",
        "NOT_SPECIFIED",
    ] = "NOT_SPECIFIED"

    languages: list[str] = Field(
        default_factory=list
    )

    availability: ExpertAvailability

    supported_needs: list[str] = Field(
        default_factory=list
    )

    target_age_groups: list[str] = Field(
        default_factory=list
    )

    resource_description: str

    contact_information: str | None = None

    official_website: str | None = None

    verification_status: Literal[
        "VERIFIED",
        "PENDING_VERIFICATION",
        "NOT_VERIFIED",
    ]

    verification_source: str | None = None

    last_verified_date: str | None = None

    human_verification_required: bool = True


# ============================================================
# 5. REFERRAL RECOMMENDATIONS FROM AGENT 3
# ============================================================

class ReferralRecommendation(BaseModel):

    referral_id: str

    linked_need: str

    referral_type: str

    reason: str

    recommended_expert_domain: ExpertDomain

    recommendation_status: Literal[
        "PROPOSED",
        "PENDING_HUMAN_REVIEW",
    ] = "PENDING_HUMAN_REVIEW"

    human_approval_required: bool = True


# ============================================================
# 6. MATCHING REQUIREMENTS
# ============================================================

class ExpertMatchingRequirement(BaseModel):

    requirement_id: str

    linked_referral: str

    expert_domain: ExpertDomain

    required_qualifications: list[str] = Field(
        default_factory=list
    )

    availability_required: bool = True


# ============================================================
# 7. MATCHING CONSTRAINTS
# ============================================================

class MatchingConstraints(BaseModel):

    preferred_location: str | None = None

    preferred_governorate: str | None = None

    preferred_languages: list[str] = Field(
        default_factory=list
    )

    preferred_modality: Literal[
        "IN_PERSON",
        "ONLINE",
        "HYBRID",
        "ANY",
    ] = "ANY"

    availability_required: bool = True

    preferred_age_group: str | None = None


# ============================================================
# 8. AGENT 4 INPUT
# ============================================================

class ExpertMatcherInput(BaseModel):

    case_id: str

    referral_recommendations: list[
        ReferralRecommendation
    ]

    matching_requirements: list[
        ExpertMatchingRequirement
    ]

    matching_constraints: MatchingConstraints

    available_resources: list[ExpertResource]


# ============================================================
# 9. MATCHING CRITERIA EVALUATION
# ============================================================

class MatchingCriteriaResult(BaseModel):

    criterion: str

    status: Literal[
        "MET",
        "NOT_MET",
        "UNKNOWN",
    ]

    explanation: str


# ============================================================
# 10. MATCHED RESOURCE
# ============================================================

class MatchedResource(BaseModel):

    resource_id: str

    resource_name: str

    resource_type: str

    expert_domain: str

    matching_score: float = Field(
        ge=0.0,
        le=1.0,
    )

    rationale: str

    criteria_results: list[
        MatchingCriteriaResult
    ]

    availability_status: str

    verification_status: str

    human_verification_required: bool = True


# ============================================================
# 11. REQUIREMENT MATCHING RESULT
# ============================================================

class RequirementMatchingResult(BaseModel):

    requirement_id: str

    linked_referral: str

    matching_status: Literal[
        "MATCH_FOUND",
        "PARTIAL_MATCH",
        "NO_MATCH_FOUND",
        "PENDING_REVIEW",
    ]

    matched_resources: list[
        MatchedResource
    ] = Field(default_factory=list)

    missing_criteria: list[str] = Field(
        default_factory=list
    )

    explanation: str


# ============================================================
# 12. HUMAN REVIEW
# ============================================================

class MatchingHumanReview(BaseModel):

    required: bool = True

    status: Literal[
        "PENDING_APPROVAL",
        "APPROVED",
        "REJECTED",
    ] = "PENDING_APPROVAL"

    reviewer_role: str = (
        "AUTHORIZED_SCHOOL_PROFESSIONAL"
    )


# ============================================================
# 13. AGENT 4 OUTPUT
# ============================================================

class ExpertMatchingResult(BaseModel):

    case_id: str

    matching_id: str

    matching_status: Literal[
        "COMPLETED",
        "PARTIALLY_COMPLETED",
        "NO_MATCH_FOUND",
    ]

    requirement_results: list[
        RequirementMatchingResult
    ]

    human_review: MatchingHumanReview
