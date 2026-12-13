"""State definition for Agent 2 LangGraph workflow."""
from langgraph.graph import MessagesState
from pydantic import BaseModel

from ..schemas.context import AgentContext, BuildPayload
from ..schemas.plan import PlanDraft


class AgentState(MessagesState):
    """Extended state for Agent 2 workflow."""

    # Input
    case_id: str
    agent_context: AgentContext | None = None
    payload: BuildPayload | None = None

    # Processing
    payload_json: str = ""
    valid_factor_ids: set[str] = set()

    # Output
    plan_draft: PlanDraft | None = None
    plan_dict: dict = {}

    # Errors/retries
    attempt: int = 0
    max_attempts: int = 2
    last_error: str | None = None

    # Metadata
    model_version: str = "agent2-gemini-0.1"


class GraphConfig(BaseModel):
    """Configuration for the graph."""
    model_name: str = "gemini-1.5-flash"
    temperature: float = 0.2
    max_retries: int = 2
    request_timeout: int = 30