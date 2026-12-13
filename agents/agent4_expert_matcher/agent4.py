
from uuid import uuid4

from .schemas import (
    ExpertMatcherInput,
    ExpertMatchingResult,
    RequirementMatchingResult,
    MatchedResource,
    MatchingCriteriaResult,
    MatchingHumanReview,
)


# ============================================================
# AGENT 4 — MULTIDISCIPLINARY EXPERT & RESOURCE MATCHER
# ============================================================

class ExpertResourceMatcher:

    def __init__(self):

        # Matching weights: total = 1.00
        self.weights = {
            "domain": 0.30,
            "qualification": 0.25,
            "location": 0.10,
            "governorate": 0.10,
            "language": 0.10,
            "modality": 0.05,
            "availability": 0.05,
            "age_group": 0.05,
        }

    # ========================================================
    # 1. NORMALIZATION
    # ========================================================

    @staticmethod
    def normalize(value: str) -> str:

        return (
            value.strip()
            .lower()
            .replace("-", "_")
            .replace(" ", "_")
        )

    # ========================================================
    # 2. DOMAIN MATCHING
    # ========================================================

    def check_domain(self, requirement, resource):

        required_domain = self.normalize(
            requirement.expert_domain
        )

        resource_domain = self.normalize(
            resource.expert_domain
        )

        if required_domain == resource_domain:

            return MatchingCriteriaResult(
                criterion="domain",
                status="MET",
                explanation=(
                    "The resource matches the required "
                    "expert domain."
                ),
            )

        return MatchingCriteriaResult(
            criterion="domain",
            status="NOT_MET",
            explanation=(
                "The resource domain does not match "
                "the requirement."
            ),
        )

    # ========================================================
    # 3. QUALIFICATION MATCHING
    # ========================================================

    def check_qualifications(self, requirement, resource):

        required = [
            self.normalize(q)
            for q in requirement.required_qualifications
        ]

        if not required:

            return MatchingCriteriaResult(
                criterion="qualification",
                status="MET",
                explanation=(
                    "No specific qualification was required."
                ),
            )

        verified_qualifications = [
            self.normalize(q.qualification)
            for q in resource.qualifications
            if q.verification_status == "VERIFIED"
        ]

        missing = [
            qualification
            for qualification in required
            if qualification not in verified_qualifications
        ]

        if not missing:

            return MatchingCriteriaResult(
                criterion="qualification",
                status="MET",
                explanation=(
                    "All required qualifications "
                    "are marked as verified."
                ),
            )

        pending_qualifications = [
            self.normalize(q.qualification)
            for q in resource.qualifications
            if q.verification_status
            == "PENDING_VERIFICATION"
        ]

        if any(
            qualification in pending_qualifications
            for qualification in missing
        ):

            return MatchingCriteriaResult(
                criterion="qualification",
                status="UNKNOWN",
                explanation=(
                    "Some required qualifications "
                    "are still pending verification."
                ),
            )

        return MatchingCriteriaResult(
            criterion="qualification",
            status="NOT_MET",
            explanation=(
                f"Missing verified qualifications: {missing}"
            ),
        )

    # ========================================================
    # 4. LOCATION MATCHING
    # ========================================================

    def check_location(self, constraints, resource):

        preferred_location = constraints.preferred_location

        if not preferred_location:

            return MatchingCriteriaResult(
                criterion="location",
                status="MET",
                explanation=(
                    "No specific location preference."
                ),
            )

        if not resource.location:

            return MatchingCriteriaResult(
                criterion="location",
                status="UNKNOWN",
                explanation=(
                    "The resource location is not specified."
                ),
            )

        preferred = self.normalize(preferred_location)
        actual = self.normalize(resource.location)

        if preferred in actual or actual in preferred:

            return MatchingCriteriaResult(
                criterion="location",
                status="MET",
                explanation=(
                    "The resource matches the preferred location."
                ),
            )

        return MatchingCriteriaResult(
            criterion="location",
            status="NOT_MET",
            explanation=(
                "The resource does not match "
                "the preferred location."
            ),
        )

    # ========================================================
    # 5. GOVERNORATE MATCHING
    # ========================================================

    def check_governorate(self, constraints, resource):

        preferred = constraints.preferred_governorate

        if not preferred:

            return MatchingCriteriaResult(
                criterion="governorate",
                status="MET",
                explanation=(
                    "No governorate preference was specified."
                ),
            )

        if not resource.governorate:

            return MatchingCriteriaResult(
                criterion="governorate",
                status="UNKNOWN",
                explanation=(
                    "The resource governorate is unknown."
                ),
            )

        if (
            self.normalize(preferred)
            == self.normalize(resource.governorate)
        ):

            return MatchingCriteriaResult(
                criterion="governorate",
                status="MET",
                explanation=(
                    "The resource is in the preferred governorate."
                ),
            )

        return MatchingCriteriaResult(
            criterion="governorate",
            status="NOT_MET",
            explanation=(
                "The resource is outside the preferred governorate."
            ),
        )

    # ========================================================
    # 6. LANGUAGE MATCHING
    # ========================================================

    def check_languages(self, constraints, resource):

        preferred = [
            self.normalize(language)
            for language in constraints.preferred_languages
        ]

        if not preferred:

            return MatchingCriteriaResult(
                criterion="language",
                status="MET",
                explanation=(
                    "No language preference was specified."
                ),
            )

        resource_languages = [
            self.normalize(language)
            for language in resource.languages
        ]

        matching_languages = [
            language
            for language in preferred
            if language in resource_languages
        ]

        if matching_languages:

            return MatchingCriteriaResult(
                criterion="language",
                status="MET",
                explanation=(
                    f"Supported languages: "
                    f"{matching_languages}"
                ),
            )

        return MatchingCriteriaResult(
            criterion="language",
            status="NOT_MET",
            explanation=(
                "None of the preferred languages "
                "are supported."
            ),
        )

    # ========================================================
    # 7. SERVICE MODALITY MATCHING
    # ========================================================

    def check_modality(self, constraints, resource):

        preferred = constraints.preferred_modality

        if preferred == "ANY":

            return MatchingCriteriaResult(
                criterion="modality",
                status="MET",
                explanation=(
                    "Any service modality is acceptable."
                ),
            )

        actual = resource.service_modality

        if actual == "NOT_SPECIFIED":

            return MatchingCriteriaResult(
                criterion="modality",
                status="UNKNOWN",
                explanation=(
                    "The service modality is not specified."
                ),
            )

        if actual == preferred:

            return MatchingCriteriaResult(
                criterion="modality",
                status="MET",
                explanation=(
                    "The service modality matches the preference."
                ),
            )

        return MatchingCriteriaResult(
            criterion="modality",
            status="NOT_MET",
            explanation=(
                "The service modality does not match."
            ),
        )

    # ========================================================
    # 8. AVAILABILITY MATCHING
    # ========================================================

    def check_availability(
        self,
        requirement,
        constraints,
        resource,
    ):

        availability_required = (
            requirement.availability_required
            or constraints.availability_required
        )

        if not availability_required:

            return MatchingCriteriaResult(
                criterion="availability",
                status="MET",
                explanation=(
                    "Availability is not mandatory."
                ),
            )

        status = resource.availability.availability_status

        if status == "AVAILABLE":

            return MatchingCriteriaResult(
                criterion="availability",
                status="MET",
                explanation=(
                    "The resource is marked as available."
                ),
            )

        if status in ["UNKNOWN", "LIMITED"]:

            return MatchingCriteriaResult(
                criterion="availability",
                status="UNKNOWN",
                explanation=(
                    f"Availability status: {status}. "
                    "Further confirmation is required."
                ),
            )

        return MatchingCriteriaResult(
            criterion="availability",
            status="NOT_MET",
            explanation=(
                "The resource is currently unavailable."
            ),
        )

    # ========================================================
    # 9. TARGET AGE MATCHING
    # ========================================================

    def check_age_group(self, constraints, resource):

        preferred_age = constraints.preferred_age_group

        if not preferred_age:

            return MatchingCriteriaResult(
                criterion="age_group",
                status="MET",
                explanation=(
                    "No age group preference was specified."
                ),
            )

        if not resource.target_age_groups:

            return MatchingCriteriaResult(
                criterion="age_group",
                status="UNKNOWN",
                explanation=(
                    "The resource target age groups "
                    "are not specified."
                ),
            )

        preferred = self.normalize(preferred_age)

        supported = [
            self.normalize(age)
            for age in resource.target_age_groups
        ]

        if preferred in supported:

            return MatchingCriteriaResult(
                criterion="age_group",
                status="MET",
                explanation=(
                    "The resource supports the required age group."
                ),
            )

        return MatchingCriteriaResult(
            criterion="age_group",
            status="NOT_MET",
            explanation=(
                "The resource does not list the required age group."
            ),
        )

    # ========================================================
    # 10. SCORE CALCULATION
    # ========================================================

    def calculate_score(self, criteria):

        score = 0.0

        for criterion in criteria:

            weight = self.weights.get(
                criterion.criterion,
                0.0,
            )

            if criterion.status == "MET":

                score += weight

        return round(score, 2)

    # ========================================================
    # 11. RESOURCE MATCHING
    # ========================================================

    def match_resource(
        self,
        requirement,
        constraints,
        resource,
    ):

        criteria = [

            self.check_domain(
                requirement,
                resource,
            ),

            self.check_qualifications(
                requirement,
                resource,
            ),

            self.check_location(
                constraints,
                resource,
            ),

            self.check_governorate(
                constraints,
                resource,
            ),

            self.check_languages(
                constraints,
                resource,
            ),

            self.check_modality(
                constraints,
                resource,
            ),

            self.check_availability(
                requirement,
                constraints,
                resource,
            ),

            self.check_age_group(
                constraints,
                resource,
            ),
        ]

        score = self.calculate_score(criteria)

        missing_criteria = [
            criterion.criterion
            for criterion in criteria
            if criterion.status != "MET"
        ]

        matched_resource = MatchedResource(

            resource_id=resource.resource_id,

            resource_name=resource.resource_name,

            resource_type=resource.resource_type,

            expert_domain=resource.expert_domain,

            matching_score=score,

            rationale=(
                f"Compatibility score: {score}. "
                f"Matched criteria: "
                f"{len(criteria) - len(missing_criteria)}"
                f"/{len(criteria)}."
            ),

            criteria_results=criteria,

            availability_status=(
                resource.availability.availability_status
            ),

            verification_status=(
                resource.verification_status
            ),

            human_verification_required=True,
        )

        return matched_resource, missing_criteria

    # ========================================================
    # 12. MATCH ONE REQUIREMENT
    # ========================================================

    def match_requirement(
        self,
        requirement,
        agent_input,
    ):

        matched_resources = []

        all_missing_criteria = []

        for resource in agent_input.available_resources:

            matched, missing = self.match_resource(

                requirement,

                agent_input.matching_constraints,

                resource,
            )

            domain_result = next(
                criterion
                for criterion in matched.criteria_results
                if criterion.criterion == "domain"
            )

            # Only resources matching the requested
            # expert domain are considered candidates.

            if domain_result.status == "MET":

                matched_resources.append(matched)

                all_missing_criteria.extend(missing)

        # Rank candidates by compatibility score.
        # Verification is displayed separately and
        # is never assumed from the matching score.

        matched_resources.sort(
            key=lambda resource: resource.matching_score,
            reverse=True,
        )

        all_missing_criteria = sorted(
            set(all_missing_criteria)
        )

        if not matched_resources:

            status = "NO_MATCH_FOUND"

        elif (
            matched_resources[0].matching_score >= 0.80
            and matched_resources[0].verification_status
            == "VERIFIED"
        ):

            status = "MATCH_FOUND"

        else:

            status = "PARTIAL_MATCH"

        explanation = (
            "Resources are ranked by compatibility. "
            "Their real-world qualifications, contact details, "
            "and availability must be confirmed before referral."
        )

        return RequirementMatchingResult(

            requirement_id=requirement.requirement_id,

            linked_referral=requirement.linked_referral,

            matching_status=status,

            matched_resources=matched_resources,

            missing_criteria=all_missing_criteria,

            explanation=explanation,
        )

    # ========================================================
    # 13. MAIN EXECUTION
    # ========================================================

    def run(self, agent_input: ExpertMatcherInput):

        requirement_results = []

        for requirement in agent_input.matching_requirements:

            result = self.match_requirement(
                requirement,
                agent_input,
            )

            requirement_results.append(result)

        if not requirement_results:

            overall_status = "NO_MATCH_FOUND"

        elif all(
            result.matching_status == "NO_MATCH_FOUND"
            for result in requirement_results
        ):

            overall_status = "NO_MATCH_FOUND"

        elif all(
            result.matching_status == "MATCH_FOUND"
            for result in requirement_results
        ):

            overall_status = "COMPLETED"

        else:

            overall_status = "PARTIALLY_COMPLETED"

        output = ExpertMatchingResult(

            case_id=agent_input.case_id,

            matching_id=(
                f"MATCH-{uuid4().hex[:8].upper()}"
            ),

            matching_status=overall_status,

            requirement_results=requirement_results,

            human_review=MatchingHumanReview(

                required=True,

                status="PENDING_APPROVAL",

                reviewer_role=(
                    "AUTHORIZED_SCHOOL_PROFESSIONAL"
                ),
            ),
        )

        return output


# ============================================================
# PUBLIC FUNCTION
# ============================================================

def run_agent4(agent_input: ExpertMatcherInput):

    matcher = ExpertResourceMatcher()

    return matcher.run(agent_input)
