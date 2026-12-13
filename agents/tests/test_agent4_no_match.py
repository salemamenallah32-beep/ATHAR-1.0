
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


def test_no_match():
    # 1. Ressource fictive : domaine différent du besoin
    resource = ExpertResource(
        resource_id="RES-003",
        resource_name="Pédiatre fictif",
        resource_type="PROFESSIONAL",
        expert_domain="MEDICAL_SUPPORT",
        qualifications=[
            ExpertQualification(
                qualification="Pédiatre",
                verification_status="VERIFIED",
            )
        ],
        location="Tunis",
        governorate="Tunis",
        service_modality="IN_PERSON",
        languages=["AR", "FR"],
        availability=ExpertAvailability(
            availability_status="AVAILABLE",
            available_slots=["Monday 10:00"],
        ),
        supported_needs=["General medical support"],
        target_age_groups=["12-18"],
        resource_description="Ressource fictive pour tester l'absence de matching.",
        contact_information=None,
        official_website=None,
        verification_status="VERIFIED",
        verification_source="Test fictif",
        last_verified_date=None,
        human_verification_required=True,
    )

    # 2. Besoin psychologique
    referral = ReferralRecommendation(
        referral_id="REF-003",
        linked_need="Psychological support",
        referral_type="PROFESSIONAL",
        reason="Psychological support is required.",
        recommended_expert_domain="PSYCHOLOGICAL_SUPPORT",
    )

    # 3. Requirement
    requirement = ExpertMatchingRequirement(
        requirement_id="REQ-003",
        linked_referral="REF-003",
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
        case_id="CASE-TEST-003",
        referral_recommendations=[referral],
        matching_requirements=[requirement],
        matching_constraints=constraints,
        available_resources=[resource],
    )

    # 6. Exécution
    result = run_agent4(agent_input)

    # 7. Vérifications
    assert result.case_id == "CASE-TEST-003"
    assert len(result.requirement_results) == 1

    matching_result = result.requirement_results[0]

    assert matching_result.matching_status == "NO_MATCH_FOUND"
    assert len(matching_result.matched_resources) == 0

    print("\nAGENT 4 NO MATCH TEST SUCCESSFUL!")
    print("Matching status:", matching_result.matching_status)
    print("Matched resources:", len(matching_result.matched_resources))


if __name__ == "__main__":
    test_no_match()
