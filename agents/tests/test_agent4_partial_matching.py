
from agent4_expert_matcher.schemas import (
    ExpertMatcherInput,
    ExpertResource,
    ReferralRecommendation,
    ExpertMatchingRequirement,
    MatchingConstraints,
    ExpertQualification,
    ExpertAvailability,
)

from agent4_expert_matcher.agent4 import run_agent4


def test_partial_matching():
    # 1. Ressource fictive avec compatibilité partielle
    resource = ExpertResource(
        resource_id="RES-002",
        resource_name="Psychologue fictif - test partiel",
        resource_type="PROFESSIONAL",
        expert_domain="PSYCHOLOGICAL_SUPPORT",
        qualifications=[
            ExpertQualification(
                qualification="Psychologue",
                verification_status="VERIFIED",
            )
        ],
        location="Sousse",
        governorate="Sousse",
        service_modality="ONLINE",
        languages=["FR"],
        availability=ExpertAvailability(
            availability_status="LIMITED",
            available_slots=["Friday 14:00"],
        ),
        supported_needs=["Psychological support"],
        target_age_groups=["12-18"],
        resource_description="Ressource fictive pour tester le matching partiel.",
        contact_information=None,
        official_website=None,
        verification_status="VERIFIED",
        verification_source="Test fictif",
        last_verified_date=None,
        human_verification_required=True,
    )

    # 2. Besoin
    referral = ReferralRecommendation(
        referral_id="REF-002",
        linked_need="Psychological support",
        referral_type="PROFESSIONAL",
        reason="Support needed based on the assessed student profile.",
        recommended_expert_domain="PSYCHOLOGICAL_SUPPORT",
    )

    # 3. Requirement
    requirement = ExpertMatchingRequirement(
        requirement_id="REQ-002",
        linked_referral="REF-002",
        expert_domain="PSYCHOLOGICAL_SUPPORT",
        required_qualifications=[
            "Psychologue spécialisé dans l'accompagnement des enfants"
        ],
        availability_required=True,
    )

    # 4. Contraintes
    constraints = MatchingConstraints(
        preferred_location="Tunis",
        preferred_governorate="Tunis",
        preferred_languages=["AR", "FR"],
        modality="IN_PERSON",
        availability_required=True,
        preferred_age_group="12-18",
    )

    # 5. Input
    agent_input = ExpertMatcherInput(
        case_id="CASE-TEST-002",
        referral_recommendations=[referral],
        matching_requirements=[requirement],
        matching_constraints=constraints,
        available_resources=[resource],
    )

    # 6. Exécution
    result = run_agent4(agent_input)

    # 7. Vérifications
    assert result.case_id == "CASE-TEST-002"
    assert len(result.requirement_results) == 1

    matching_result = result.requirement_results[0]

    assert matching_result.matching_status in [
        "PARTIAL_MATCH",
        "NO_MATCH_FOUND",
        "PENDING_REVIEW",
    ]

    print("\nAGENT 4 PARTIAL MATCHING TEST SUCCESSFUL!")
    print("Matching status:", matching_result.matching_status)
    print("Matched resources:", len(matching_result.matched_resources))

    if matching_result.matched_resources:
        print(
            "Rationale:",
            matching_result.matched_resources[0].rationale,
        )


if __name__ == "__main__":
    test_partial_matching()
