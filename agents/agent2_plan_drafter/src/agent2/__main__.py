"""CLI entry point for Agent 2."""
import asyncio
import sys

from .config import settings
from .graph.workflow import GraphConfig, run_workflow


async def main():
    if len(sys.argv) < 2:
        print("Usage: python -m agent2 <case_id>")  # noqa: T201
        sys.exit(1)

    case_id = sys.argv[1]
    config = GraphConfig(
        model_name=settings.llm_model,
        temperature=0.2,
        max_retries=2,
        request_timeout=settings.request_timeout,
    )

    try:
        result = await run_workflow(case_id, config)
        print(f"Success: {result.get('summary', 'Plan generated')}")  # noqa: T201
    except Exception as e:
        print(f"Error: {e}")  # noqa: T201
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())