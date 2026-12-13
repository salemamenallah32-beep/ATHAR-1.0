
from agent4_expert_matcher.schemas import (
    ExpertQualification,
    ExpertAvailability,
    ExpertResource,
    ReferralRecommendation,
    ExpertMatchingRequirement,
    MatchingConstraints,
    ExpertMatcherInput,
    MatchingCriteriaResult,
    MatchedResource,
    RequirementMatchingResult,
    MatchingHumanReview,
    ExpertMatchingResult,
)


# ============================================================
# TEST 1 — AGENT 4 INPUT VALIDATION
# ============================================================

def test_agent4_input():

    # Fictitious resource for testing only
    resource = ExpertResource(
        resource_id="RES-001",
        resource_name="Example Learning Support Center",
        resource_type="ORGANIZATION",
        expert_domain="LEARNING_SUPPORT",

        qualifications=[
            ExpertQualification(
                qualification="Learning Support Specialist",
                verification_status="VERIFIED"
            )
        ],

        location="Tunis",

        service_modality="IN_PERSON",

        languages=["Arabic", "French"],

        availability=ExpertAvailability(
            availability_status="AVAILABLE",
            available_slots=["Monday 10:00", "Wednesday 14:00"]
        ),

        supported_needs=[
            "Mathematics learning difficulty",
            "Extra academic support"
        ],

        resource_description=(
            "Fictitious center providing academic support."
        ),

        verification_status="VERIFIED"
    )

    referral = ReferralRecommendation(
        referral_id="REF-001",
        linked_need="N-002",
        referral_type="EDUCATIONAL_SUPPORT",
        reason="The student has a mathematics learning difficulty.",
        recommended_expert_domain="LEARNING_SUPPORT",
        recommendation_status="PENDING_HUMAN_REVIEW",
        human_approval_required=True
    )

    requirement = ExpertMatchingRequirement(
        requirement_id="REQ-001",
        linked_referral="REF-001",
        expert_domain="LEARNING_SUPPORT",
        required_qualifications=[
            "Learning Support Specialist"
        ],
        availability_required=True
    )

    constraints = MatchingConstraints(
        preferred_location="Tunis",
        preferred_languages=["Arabic", "French"],
        preferred_modality="IN_PERSON",
        availability_required=True
    )

    agent_input = ExpertMatcherInput(
        case_id="CASE-001",
        referral_recommendations=[referral],
        matching_requirements=[requirement],
        matching_constraints=constraints,
        available_resources=[resource]
    )

    assert agent_input.case_id == "CASE-001"
    assert len(agent_input.available_resources) == 1
    assert agent_input.available_resources[0].resource_id == "RES-001"

    print("AGENT 4 INPUT VALIDATION SUCCESSFUL!")


# ============================================================
# TEST 2 — AGENT 4 OUTPUT VALIDATION
# ============================================================

def test_agent4_output():

    criteria = [
        MatchingCriteriaResult(
            criterion="Expert domain",
            status="MET",
            explanation="The resource specializes in learning support."
        ),

        MatchingCriteriaResult(
            criterion="Required qualification",
            status="MET",
            explanation="The qualification is marked as verified."
        ),

        MatchingCriteriaResult(
            criterion="Location",
            status="MET",
            explanation="The resource is located in Tunis."
        ),

        MatchingCriteriaResult(
            criterion="Languages",
            status="MET",
            explanation="Arabic and French are supported."
        ),

        MatchingCriteriaResult(
            criterion="Availability",
            status="MET",
            explanation="The resource is marked as available."
        )
    ]

    matched_resource = MatchedResource(
        resource_id="RES-001",
        resource_name="Example Learning Support Center",
        resource_type="ORGANIZATION",
        expert_domain="LEARNING_SUPPORT",
        matching_score=0.95,
        rationale=(
            "The fictitious resource meets the required "
            "domain, qualification, location, language, "
            "and availability criteria."
        ),
        criteria_results=criteria,
        availability_status="AVAILABLE",
        verification_status="VERIFIED",
        human_verification_required=True
    )

    requirement_result = RequirementMatchingResult(
        requirement_id="REQ-001",
        linked_referral="REF-001",
        matching_status="MATCH_FOUND",
        matched_resources=[matched_resource],
        missing_criteria=[],
        explanation=(
            "A candidate resource matches the requirement. "
            "Human verification and approval are still required."
        )
    )

    human_review = MatchingHumanReview(
        required=True,
        status="PENDING_APPROVAL",
        reviewer_role="AUTHORIZED_SCHOOL_PROFESSIONAL"
    )

    agent_output = ExpertMatchingResult(
        case_id="CASE-001",
        matching_id="MATCH-001",
        matching_status="COMPLETED",
        requirement_results=[requirement_result],
        human_review=human_review
    )

    assert agent_output.case_id == "CASE-001"
    assert agent_output.matching_status == "COMPLETED"

    assert (
        agent_output.human_review.status
        == "PENDING_APPROVAL"
    )

    assert (
        agent_output.requirement_results[0]
        .matched_resources[0]
        .matching_score
        == 0.95
    )

    print("AGENT 4 OUTPUT VALIDATION SUCCESSFUL!")


# ============================================================
# MAIN
# ============================================================

if __name__ == "__main__":

    test_agent4_input()

    test_agent4_output()

    print("\nALL AGENT 4 SCHEMA TESTS PASSED!")
