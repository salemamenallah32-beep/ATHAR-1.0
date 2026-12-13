"""Agent 2 - FastAPI server for plan generation."""
import logging
from contextlib import asynccontextmanager

from fastapi import BackgroundTasks, FastAPI, Header, HTTPException
from pydantic import BaseModel

from .client.athar_api import close_client
from .config import settings
from .graph.workflow import GraphConfig, run_workflow

# Configure logging
logging.basicConfig(level=settings.log_level)
logger = logging.getLogger(__name__)


class RunResponse(BaseModel):
    """Response for /run/{case_id} endpoint."""
    case_id: str
    status: str
    message: str


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager."""
    logger.info("Agent 2 starting up...")
    yield
    logger.info("Agent 2 shutting down...")
    await close_client()


app = FastAPI(
    title="ATHAR Agent 2",
    description="Plan Generation Agent",
    version="0.1.0",
    lifespan=lifespan,
)


def verify_internal_secret(x_internal_secret: str = Header(...)) -> None:
    """Verify the internal secret header."""
    if x_internal_secret != settings.agent2_internal_secret:
        raise HTTPException(status_code=401, detail="Invalid internal secret")


@app.get("/health")
async def health_check() -> dict:
    """Health check endpoint."""
    return {"status": "ok", "service": "athar-agent2", "version": "0.1.0"}


@app.post("/run/{case_id}", response_model=RunResponse)
async def run_agent(
    case_id: str,
    background_tasks: BackgroundTasks,
    x_internal_secret: str = Header(...),
) -> RunResponse:
    """
    Trigger plan generation for a case.
    Protected by X-Internal-Secret header.
    Runs in background task.
    """
    verify_internal_secret(x_internal_secret)

    logger.info(f"Received request to run Agent 2 for case {case_id}")

    async def run_in_background():
        try:
            config = GraphConfig(
                model_name=settings.llm_model,
                temperature=0.2,
                max_retries=2,
                request_timeout=settings.request_timeout,
            )
            result = await run_workflow(case_id, config)
            summary = result.get("summary", "No summary")
            logger.info(f"Agent 2 completed for case {case_id}: {summary}")
        except Exception as e:
            logger.error(f"Agent 2 failed for case {case_id}: {e}")

    background_tasks.add_task(run_in_background)

    return RunResponse(
        case_id=case_id,
        status="accepted",
        message="Plan generation started in background",
    )


# For direct execution
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8002)