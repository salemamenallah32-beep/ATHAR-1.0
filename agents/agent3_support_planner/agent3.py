
import os

from .schemas import SupportPlannerInput, SupportPlan


# ============================================================
# 1. CONFIGURATION
# ============================================================

MODEL_NAME = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

_client = None


def llm_available() -> bool:
    """True when a Gemini key is configured (the deterministic planner is used otherwise)."""
    return bool(os.getenv("GEMINI_API_KEY"))


def get_client():
    """Create the Gemini client lazily, so importing this module never needs a key."""
    global _client
    if _client is None:
        try:
            from dotenv import load_dotenv
            load_dotenv()
        except ImportError:
            pass
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            raise ValueError("GEMINI_API_KEY is not set.")
        from google import genai
        _client = genai.Client(api_key=api_key)
    return _client


# ============================================================
# 2. SYSTEM PROMPT
# ============================================================

SYSTEM_PROMPT = """
You are NAJDA AI Agent 3: Multidisciplinary Support Planner.

Your mission is to generate a personalized, structured and
actionable support plan for a student based on validated
information received from Agent 2.

IMPORTANT RULES:

1. Use only the information provided in the input.
2. Never invent facts about the student.
3. Distinguish confirmed factors from unknown information.
4. Every objective and support action must be linked to
   an identified student need.
5. Recommendations must be realistic, personalized and
   appropriate to the student's school level.
6. Consider educational, social, accessibility and
   well-being dimensions when relevant.
7. Do not make medical or psychological diagnoses.
8. A referral to a medical or psychological professional
   must only be proposed when the provided evidence
   justifies it.
9. Do not invent experts, organizations, services,
   availability or resources.
10. Agent 4 will search for real experts and resources
    using the matching requirements you generate.
11. Human approval is mandatory before the plan is
    implemented.
12. The plan must remain in DRAFT status.
13. Do not automatically escalate medical or social actions.
14. If information is missing, acknowledge the uncertainty
    and propose an appropriate way to clarify it.
15. Do not expose unnecessary sensitive student information.

OUTPUT REQUIREMENTS:

Generate a valid SupportPlan matching the provided
Pydantic response schema.

The plan must include:
- A concise plan summary
- Personalized support objectives
- Concrete support actions
- Referral recommendations when justified
- Expert matching requirements for Agent 4
- A follow-up roadmap
- Monitoring recommendations
- Mandatory human review

For referral recommendations:
- Explain the reason.
- Link each referral to a specific student need.
- Keep recommendations as proposals.
- Require human approval.

For expert matching requirements:
- Specify the professional domain.
- Include relevant qualifications when needed.
- Do not invent an actual expert.

For the follow-up roadmap:
- Define logical phases.
- Specify responsible roles.
- Define completion criteria.

The generated plan must be supportive, inclusive,
non-discriminatory and focused on the student's well-being.
"""


# ============================================================
# 3. SUPPORT PLAN GENERATION
# ============================================================

def generate_support_plan(
    validated_input: SupportPlannerInput
) -> SupportPlan:


    # Convert validated input into JSON
    input_json = validated_input.model_dump_json(indent=2)

    # Build the request prompt
    user_prompt = f"""
Generate a multidisciplinary support plan
for the following student case.

INPUT DATA:

{input_json}

Generate the complete SupportPlan.
"""


    # ========================================================
    # 4. GEMINI API CALL
    # ========================================================

    response = get_client().models.generate_content(
        model=MODEL_NAME,

        contents=user_prompt,

        config={
            "system_instruction": SYSTEM_PROMPT,
            "response_mime_type": "application/json",
            "response_schema": SupportPlan,
            "temperature": 0.2,
        },
    )


    # ========================================================
    # 5. VALIDATE GEMINI OUTPUT
    # ========================================================

    if response.parsed is not None:

        generated_plan = SupportPlan.model_validate(
            response.parsed
        )

    elif response.text:

        generated_plan = SupportPlan.model_validate_json(
            response.text
        )

    else:

        raise ValueError(
            "Gemini returned an empty response."
        )


    # ========================================================
    # 6. SAFETY AND CONSISTENCY CHECKS
    # ========================================================

    if generated_plan.case_id != validated_input.case_id:

        raise ValueError(
            "Generated plan case_id does not match input case_id."
        )

    # Enforce draft status
    generated_plan.plan_status = "DRAFT"

    # Human review is mandatory
    generated_plan.human_review.required = True

    generated_plan.human_review.status = "PENDING_APPROVAL"


    # ========================================================
    # 7. RETURN GENERATED PLAN
    # ========================================================

    return generated_plan


# ============================================================
# 8. DETERMINISTIC PLANNER (no LLM key, or LLM failure)
# ============================================================

# Keyword -> (action, responsible role, expert domain for Agent 4). Plain rules, so the
# fallback plan is explainable and never invents a fact about the student.
_RULES = [
    (("transport", "distance", "bus", "déménag"),
     "Arrange a transport-assistance referral with the family", "case_manager", "SOCIAL_SUPPORT"),
    (("math", "reading", "lecture", "pedagog", "learning", "apprentissage", "academic"),
     "Weekly small-group tutoring on the subjects in difficulty", "teacher", "LEARNING_SUPPORT"),
    (("social", "socio", "fee", "frais", "economic", "hardship", "work"),
     "Meet the family to review social-support options", "case_manager", "SOCIAL_SUPPORT"),
    (("wellbeing", "well-being", "anxiety", "mood", "conflict", "withdraw", "psycholog"),
     "Regular check-in with the school counselor", "support_staff", "PSYCHOLOGICAL_SUPPORT"),
    (("access", "vision", "visual", "hearing", "accessib"),
     "Adapt classroom materials and seating; request an accessibility assessment",
     "support_staff", "EDUCATIONAL_INCLUSION"),
]


def _rule_for(text: str):
    low = text.lower()
    for keys, action, role, domain in _RULES:
        if any(k in low for k in keys):
            return action, role, domain
    return "Agree on a follow-up meeting with the family and the teacher", "case_manager", "GENERAL_SUPPORT"


def deterministic_support_plan(validated_input: SupportPlannerInput) -> SupportPlan:
    """Build a SupportPlan from the confirmed factors / needs with fixed rules (no LLM)."""
    from .schemas import (ExpertMatchingRequirement, FollowUpRoadmap, HumanReview,
                          MonitoringRecommendations, ReferralRecommendation, RoadmapStep,
                          SupportAction, SupportObjective)

    needs = list(validated_input.student_needs)
    if not needs:  # derive one need per confirmed factor
        from .schemas import StudentNeed
        needs = [StudentNeed(need_id=f"N-{i + 1:03d}", need=f"Support related to: {f.factor}",
                             linked_factor=f.factor_id)
                 for i, f in enumerate(validated_input.confirmed_factors)]
    if not needs:
        from .schemas import StudentNeed
        needs = [StudentNeed(need_id="N-001", need="Clarify the student's situation", linked_factor="unknown")]

    objectives, actions, referrals, requirements = [], [], [], []
    for i, n in enumerate(needs, 1):
        factor_text = next((f.factor for f in validated_input.confirmed_factors
                            if f.factor_id == n.linked_factor), n.linked_factor)
        what, role, domain = _rule_for(f"{n.need} {factor_text}")
        objectives.append(SupportObjective(
            objective_id=f"O-{i:03d}", objective=f"Reduce the impact of: {n.need}",
            linked_need=n.need_id, indicator="attendance_rate" if domain == "SOCIAL_SUPPORT" else "math_score",
            target="attendance_rate >= 85" if domain == "SOCIAL_SUPPORT" else "math_score >= 10"))
        actions.append(SupportAction(
            action_id=f"A{i}", linked_need=n.need_id, action=what, responsible_role=role,
            priority="HIGH" if i == 1 else "MEDIUM", frequency="weekly",
            expected_outcome=f"Measurable progress on: {n.need}",
            progress_indicator=objectives[-1].target))
        referrals.append(ReferralRecommendation(
            referral_id=f"REF-{i:03d}", linked_need=n.need_id, referral_type="SUPPORT_SERVICE",
            reason=f"Proposed to address: {n.need}", recommended_expert_domain=domain,
            recommendation_status="PENDING_HUMAN_REVIEW"))
        requirements.append(ExpertMatchingRequirement(
            requirement_id=f"REQ-{i:03d}", linked_referral=f"REF-{i:03d}", expert_domain=domain))

    return SupportPlan(
        case_id=validated_input.case_id, plan_id=f"PLAN-{validated_input.case_id}",
        plan_summary=("Draft plan built from the validated factors with fixed rules "
                      "(no language model). It must be reviewed by a school professional."),
        objectives=objectives, support_actions=actions, referral_recommendations=referrals,
        expert_matching_requirements=requirements,
        follow_up_roadmap=FollowUpRoadmap(steps=[
            RoadmapStep(step_id="S1", phase="Start", action="Human approval of the plan",
                        responsible_role="case_manager", completion_criteria="Plan approved at lock 3"),
            RoadmapStep(step_id="S2", phase="Run", action="Carry out the actions",
                        responsible_role="teacher", completion_criteria="All actions reported"),
            RoadmapStep(step_id="S3", phase="Review", action="Follow-up review (Agent 6 + lock 4)",
                        responsible_role="case_manager", completion_criteria="Decision recorded"),
        ]),
        monitoring_recommendations=MonitoringRecommendations(
            review_frequency="every 4 weeks", indicators=["attendance_rate", "math_score"],
            reevaluation_conditions=["new signal reported", "indicator decreases"]),
        human_review=HumanReview(),
    )


def plan_for(validated_input: SupportPlannerInput) -> tuple[SupportPlan, str]:
    """Gemini when a key is set, the deterministic planner otherwise (or if Gemini fails).
    Returns (plan, source) where source is "gemini" or "rules"."""
    if llm_available():
        try:
            return generate_support_plan(validated_input), "gemini"
        except Exception:
            pass
    return deterministic_support_plan(validated_input), "rules"
