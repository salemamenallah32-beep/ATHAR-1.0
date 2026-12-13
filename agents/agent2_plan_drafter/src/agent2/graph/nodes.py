"""Nodes for Agent 2 LangGraph workflow."""
import json
from typing import Any

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_google_genai import ChatGoogleGenerativeAI

from ..config import settings
from ..guardrails import CheckError, run_all_checks
from ..prompts import ANALYZE_PROMPT, PLAN_GENERATION_PROMPT, SYSTEM_PROMPT
from ..schemas.context import BuildPayload, build_payload
from ..schemas.plan import PlanDraft
from .state import AgentState, GraphConfig


async def fetch_context(state: AgentState) -> dict[str, Any]:
    """Fetch agent-context from backend API."""
    from ..client.athar_api import get_client

    client = get_client()
    context = await client.get_agent_context(state.case_id)

    # Check status - must be in planning phase
    valid_statuses = {"planning", "plan_pending_approval", "cause_analysis_pending"}
    if context.status not in valid_statuses:
        raise ValueError(f"Case status is '{context.status}', expected one of {valid_statuses}")

    return {"agent_context": context}


def prepare_payload(state: AgentState) -> dict[str, Any]:
    """Build minimized payload for LLM."""
    context = state.agent_context
    payload = build_payload(context.model_dump())
    payload_obj = BuildPayload.model_validate(payload)
    payload_json = json.dumps(payload, ensure_ascii=False)

    # Compute valid factor IDs for later validation
    from ..guardrails.checks import validate_refs
    valid_factor_ids = validate_refs(payload_obj)

    return {
        "payload": payload_obj,
        "payload_json": payload_json,
        "valid_factor_ids": valid_factor_ids,
    }


async def analyze_case(state: AgentState, config: GraphConfig) -> dict[str, Any]:
    """Analyze the case context and identify key needs (intermediate step)."""
    llm = ChatGoogleGenerativeAI(
        model=config.model_name,
        temperature=config.temperature,
        google_api_key=settings.llm_api_key,
        convert_system_message_to_human=True,
    )

    # Combine system + analyze prompts
    full_system = SYSTEM_PROMPT + "\n\n" + ANALYZE_PROMPT

    messages = [
        SystemMessage(content=full_system),
        HumanMessage(content=state.payload_json),
    ]

    try:
        # Just get analysis as text - we don't need structured output here
        response = await llm.ainvoke(messages)
        # Store analysis in messages for next step
        return {"messages": [response], "last_error": None}
    except Exception as e:
        return {"last_error": f"Analysis failed: {e}"}


async def generate_plan(state: AgentState, config: GraphConfig) -> dict[str, Any]:
    """Generate the plan draft using structured output."""
    llm = ChatGoogleGenerativeAI(
        model=config.model_name,
        temperature=config.temperature,
        google_api_key=settings.llm_api_key,
        convert_system_message_to_human=True,
    )

    # Combine system + plan generation prompts
    full_system = SYSTEM_PROMPT + "\n\n" + PLAN_GENERATION_PROMPT

    # Include analysis from previous step
    analysis_text = ""
    for msg in state.messages:
        if hasattr(msg, 'content') and msg.content:
            analysis_text = msg.content
            break

    messages = [
        SystemMessage(content=full_system),
        HumanMessage(
            content=f"Contexte:\n{state.payload_json}\n\nAnalyse préalable:\n{analysis_text}"
        ),
    ]

    try:
        # Use structured output for PlanDraft
        structured_llm = llm.with_structured_output(PlanDraft)
        plan = await structured_llm.ainvoke(messages)
        # Ensure model_version is set
        plan.model_version = state.model_version
        return {"plan_draft": plan, "last_error": None}
    except Exception as e:
        return {"last_error": f"Plan generation failed: {e}"}


def validate_plan(state: AgentState) -> dict[str, Any]:
    """Run deterministic checks on generated plan."""
    plan = state.plan_draft
    payload = state.payload

    try:
        validated = run_all_checks(plan, payload)
        return {"plan_draft": validated, "last_error": None}
    except CheckError as e:
        return {"last_error": f"Validation failed: {e}"}


async def submit_plan(state: AgentState) -> dict[str, Any]:
    """Submit validated plan to backend."""
    from ..client.athar_api import get_client

    client = get_client()
    try:
        result = await client.submit_plan_draft(state.case_id, state.plan_draft)
        plan_dict = state.plan_draft.model_dump(mode="json", exclude_none=True)
        plan_dict["submission_result"] = result
        return {"plan_dict": plan_dict, "last_error": None}
    except Exception as e:
        return {"last_error": f"Submission failed: {e}"}


def format_output(state: AgentState) -> dict[str, Any]:
    """Format final output."""
    plan_dict = state.plan_draft.model_dump(mode="json", exclude_none=True)
    return {"plan_dict": plan_dict}


def increment_attempt(state: AgentState) -> dict[str, Any]:
    """Increment attempt counter."""
    return {"attempt": state.attempt + 1}


def should_retry(state: AgentState) -> str:
    """Decide whether to retry or fail."""
    if state.last_error and state.attempt < state.max_attempts:
        return "retry"
    if state.last_error:
        return "fail"
    return "success"


def should_retry_generate(state: AgentState) -> str:
    """Decide whether to retry generation or fail."""
    if state.last_error and state.attempt < state.max_attempts:
        return "retry"
    if state.last_error:
        return "fail"
    return "validate"