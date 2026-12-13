"""Agent 3 - Multidisciplinary Support Planner (Gemini, with a deterministic fallback)."""
from .agent3 import deterministic_support_plan, generate_support_plan, llm_available, plan_for
from .schemas import SupportPlan, SupportPlannerInput

__all__ = ["SupportPlan", "SupportPlannerInput", "generate_support_plan",
           "deterministic_support_plan", "plan_for", "llm_available"]
