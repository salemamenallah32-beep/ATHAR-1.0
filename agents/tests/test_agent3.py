import os

import pytest

from agent3_fixture import input_data
from agent3_support_planner import SupportPlannerInput, deterministic_support_plan, generate_support_plan


def test_input_validates():
    assert SupportPlannerInput(**input_data).case_id == "CASE-001"


def test_deterministic_plan_is_a_reviewable_draft():
    v = SupportPlannerInput(**input_data)
    plan = deterministic_support_plan(v)
    assert plan.case_id == v.case_id and plan.plan_status == "DRAFT"
    assert plan.human_review.required and plan.human_review.status == "PENDING_APPROVAL"
    assert plan.support_actions and len(plan.expert_matching_requirements) == len(plan.support_actions)
    domains = {r.expert_domain for r in plan.expert_matching_requirements}
    assert "SOCIAL_SUPPORT" in domains            # transport factor
    assert "LEARNING_SUPPORT" in domains          # mathematics need


@pytest.mark.skipif(not os.getenv("GEMINI_API_KEY"), reason="needs GEMINI_API_KEY (live LLM call)")
def test_gemini_plan():
    v = SupportPlannerInput(**input_data)
    plan = generate_support_plan(v)
    assert plan.case_id == v.case_id and plan.plan_status == "DRAFT"
