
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


def test_agent4_matching():
    # 1. Ressource fictive : psychologue scolaire
    resource = ExpertResource(
        resource_id="RES-001",
        resource_name="Psychologue scolaire fictif",
        resource_type="PROFESSIONAL",
        expert_domain="PSYCHOLOGICAL_SUPPORT",
        qualifications=[
            ExpertQualification(
                qualification="Psychologue spécialisé dans l'accompagnement des enfants",
                verification_status="VERIFIED",
            )
        ],
        location="Tunis",
        governorate="Tunis",
        service_modality="IN_PERSON",
        languages=["AR", "FR"],
        availability=ExpertAvailability(
            availability_status="AVAILABLE",
            available_slots=["Monday 09:00"],
        ),
        supported_needs=["Psychological support"],
        target_age_groups=["12-18"],
        resource_description="Ressource fictive pour tester Agent 4.",
        contact_information=None,
        official_website=None,
        verification_status="VERIFIED",
        verification_source="Test fictif",
        last_verified_date=None,
        human_verification_required=True,
    )

    # 2. Besoin de l'élève
    referral = ReferralRecommendation(
        referral_id="REF-001",
        linked_need="Psychological support",
        referral_type="PROFESSIONAL",
        reason="Support needed based on the assessed student profile.",
        recommended_expert_domain="PSYCHOLOGICAL_SUPPORT",
    )

    # 3. Requirement de matching
    requirement = ExpertMatchingRequirement(
        requirement_id="REQ-001",
        linked_referral="REF-001",
        expert_domain="PSYCHOLOGICAL_SUPPORT",
        required_qualifications=[
            "Psychologue spécialisé dans l'accompagnement des enfants"
        ],
        availability_required=True,
    )

    # 4. Contraintes de recherche
    constraints = MatchingConstraints(
        preferred_location="Tunis",
        preferred_governorate="Tunis",
        preferred_languages=["AR", "FR"],
        modality="IN_PERSON",
        availability_required=True,
        preferred_age_group="12-18",
    )

    # 5. Input de l'Agent 4
    agent_input = ExpertMatcherInput(
        case_id="CASE-TEST-001",
        referral_recommendations=[referral],
        matching_requirements=[requirement],
        matching_constraints=constraints,
        available_resources=[resource],
    )

    # 6. Exécution de l'Agent 4
    result = run_agent4(agent_input)

    # 7. Vérifications
    assert result.case_id == "CASE-TEST-001"
    assert len(result.requirement_results) == 1

    matching_result = result.requirement_results[0]

    assert matching_result.matching_status == "MATCH_FOUND"
    assert len(matching_result.matched_resources) > 0

    matched_resource = matching_result.matched_resources[0]

    # 8. Affichage des résultats
    print("\nAGENT 4 MATCHING TEST SUCCESSFUL!")
    print("Matching status:", matching_result.matching_status)
    print("Matched resource:", matched_resource.resource_id)
    print("Rationale:", matched_resource.rationale)


if __name__ == "__main__":
    test_agent4_matching()
