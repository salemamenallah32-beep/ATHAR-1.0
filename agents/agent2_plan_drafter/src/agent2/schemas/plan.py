"""Output schemas - matches backend's plan-draft API contract exactly."""
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class ActionIn(BaseModel):
    """Action in a plan draft."""
    model_config = ConfigDict(extra="forbid")

    title: str
    description: str = ""
    support_class: Literal["learning", "attendance_access", "social_wellbeing", "accessibility"]
    owner_role: Literal[
        "admin",
        "case_manager",
        "teacher",
        "support_staff",
        "authorized_reviewer",
        "follow_up_staff",
        "leadership",
        "family",
        "student",
        "agent",
    ]
    owner_name: str | None = None
    due_date: str | None = None
    indicator: str | None = None
    target: str | None = None
    expected_outcome: str = ""
    factor_ids: list[int] = Field(default_factory=list)


class PlanDraft(BaseModel):
    """Complete plan draft output for POST /cases/{id}/plans."""
    model_config = ConfigDict(extra="forbid")

    objectives: list[str] = Field(min_length=1)
    actions: list[ActionIn] = Field(min_length=1)
    summary: str = ""
    model_version: str