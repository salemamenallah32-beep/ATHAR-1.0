"""Tests for Athar API client."""
from unittest.mock import AsyncMock, MagicMock

import httpx
import pytest

from src.agent2.client.athar_api import (
    AtharAPIClient,
    AuthError,
    ConflictError,
    NotFoundError,
    ValidationError,
)
from src.agent2.schemas.context import AgentContext
from src.agent2.schemas.plan import ActionIn, PlanDraft


class MockResponse:
    """Mock httpx Response."""
    def __init__(self, status_code: int, json_data: dict = None, text: str = ""):
        self.status_code = status_code
        self._json_data = json_data or {}
        self.text = text

    def json(self):
        return self._json_data

    def raise_for_status(self):
        if self.status_code >= 400:
            raise httpx.HTTPStatusError(
                f"HTTP {self.status_code}", request=MagicMock(), response=self
            )


def make_async_mock(return_value):
    """Create an AsyncMock that returns the given value when awaited."""
    mock = AsyncMock()
    mock.return_value = return_value
    return mock


@pytest.fixture
def mock_client():
    """Create a client with mocked HTTP client."""
    client = AtharAPIClient(
        base_url="http://test:8000",
        token="test-token",
    )
    client._client = AsyncMock()
    return client


@pytest.mark.asyncio
async def test_get_agent_context(mock_client):
    """Test fetching agent context."""
    context_data = {
        "case_id": "CASE-001",
        "student_id": "STU-001",
        "grade": "4e année primaire",
        "campus": "Tunis",
        "language": "fr",
        "consents": {
            "academic_records": True,
            "surveys": True,
            "family_contact": True,
            "guardian_consent": True,
        },
        "status": "planning",
        "events": [],
        "signals": [],
        "classification": [],
        "questionnaires": [],
        "factors": [],
        "current_plan": None,
        "progress_reports": [],
    }

    mock_resp = MockResponse(200, context_data)
    mock_client._client.request = make_async_mock(mock_resp)

    context = await mock_client.get_agent_context("CASE-001")

    assert isinstance(context, AgentContext)
    assert context.case_id == "CASE-001"
    assert context.student_id == "STU-001"


@pytest.mark.asyncio
async def test_submit_plan_draft(mock_client):
    """Test submitting plan draft."""
    mock_resp = MockResponse(200, {"plan_id": "PLAN-001", "status": "ok"})
    mock_client._client.request = make_async_mock(mock_resp)

    plan = PlanDraft(
        objectives=["Améliorer les mathématiques"],
        actions=[
            ActionIn(
                title="Tutorat maths",
                description="Séances hebdomadaires",
                support_class="learning",
                owner_role="teacher",
                factor_ids=[1],
            )
        ],
        summary="Plan pour les maths",
        model_version="test",
    )

    result = await mock_client.submit_plan_draft("CASE-001", plan)

    assert result == {"plan_id": "PLAN-001", "status": "ok"}


@pytest.mark.asyncio
async def test_error_handling(mock_client):
    """Test various error status codes."""
    errors = [
        (401, AuthError),
        (403, AuthError),
        (404, NotFoundError),
        (409, ConflictError),
        (422, ValidationError),
    ]

    for status, exc_class in errors:
        mock_resp = MockResponse(status, text=f"Error {status}")
        mock_client._client.request = make_async_mock(mock_resp)

        with pytest.raises(exc_class):
            await mock_client._request("GET", "/test")


@pytest.mark.asyncio
async def test_health_check(mock_client):
    """Test health check endpoint."""
    mock_resp = MockResponse(200, {"status": "ok", "version": "0.1.0"})
    mock_client._client.get = make_async_mock(mock_resp)

    result = await mock_client.health_check()

    assert result["status"] == "ok"