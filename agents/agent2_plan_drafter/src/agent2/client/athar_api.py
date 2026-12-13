"""Authenticated client for Athar Backend API."""

import httpx
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential

from ..config import settings
from ..schemas.context import AgentContext
from ..schemas.plan import PlanDraft


class AtharAPIError(Exception):
    """Base exception for API errors."""
    def __init__(self, message: str, status_code: int, response_text: str):
        super().__init__(message)
        self.status_code = status_code
        self.response_text = response_text


class AuthError(AtharAPIError):
    """Authentication/authorization error."""
    pass


class NotFoundError(AtharAPIError):
    """Resource not found."""
    pass


class ConflictError(AtharAPIError):
    """State conflict (e.g., duplicate submission)."""
    pass


class ValidationError(AtharAPIError):
    """Request validation error (422)."""
    pass


class AtharAPIClient:
    """Client for Athar Backend with token-based authentication."""

    def __init__(
        self,
        base_url: str | None = None,
        token: str | None = None,
        timeout: float | None = None,
    ):
        self.base_url = (base_url or settings.athar_api_url).rstrip("/")
        self.token = token or settings.athar_agent_token
        self.timeout = timeout or settings.request_timeout

        self._client = httpx.AsyncClient(timeout=self.timeout)
        self._client.headers["Authorization"] = f"Bearer {self.token}"

    async def __aenter__(self) -> "AtharAPIClient":
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb) -> None:
        await self._client.aclose()

    def _handle_error(self, resp: httpx.Response) -> None:
        """Raise appropriate exception for error responses."""
        if resp.status_code == 401:
            raise AuthError("Token expired or invalid", 401, resp.text)
        if resp.status_code == 403:
            raise AuthError("Access denied", 403, resp.text)
        if resp.status_code == 404:
            raise NotFoundError("Resource not found", 404, resp.text)
        if resp.status_code == 409:
            raise ConflictError("State conflict", 409, resp.text)
        if resp.status_code == 422:
            raise ValidationError("Validation error", 422, resp.text)
        resp.raise_for_status()

    @retry(
        wait=wait_exponential(multiplier=1, min=1, max=10),
        stop=stop_after_attempt(2),
        retry=retry_if_exception_type((AuthError, httpx.RequestError)),
        reraise=True,
    )
    async def _request(self, method: str, path: str, **kwargs) -> httpx.Response:
        """Make authenticated request with retry on network/auth errors."""
        resp = await self._client.request(method, f"{self.base_url}{path}", **kwargs)
        self._handle_error(resp)
        return resp

    async def get_agent_context(self, case_id: str) -> AgentContext:
        """GET /cases/{case_id}/agent-context"""
        resp = await self._request("GET", f"/cases/{case_id}/agent-context")
        return AgentContext.model_validate(resp.json())

    async def submit_plan_draft(self, case_id: str, plan: PlanDraft) -> dict:
        """POST /cases/{case_id}/plans"""
        resp = await self._request(
            "POST",
            f"/cases/{case_id}/plans",
            json=plan.model_dump(mode="json", exclude_none=True),
        )
        return resp.json()

    async def health_check(self) -> dict:
        """GET /health"""
        resp = await self._client.get(f"{self.base_url}/health")
        resp.raise_for_status()
        return resp.json()


_client_instance: AtharAPIClient | None = None


def get_client() -> AtharAPIClient:
    """Get singleton client instance."""
    global _client_instance
    if _client_instance is None:
        _client_instance = AtharAPIClient()
    return _client_instance


async def close_client() -> None:
    """Close the singleton client."""
    global _client_instance
    if _client_instance is not None:
        await _client_instance._client.aclose()
        _client_instance = None