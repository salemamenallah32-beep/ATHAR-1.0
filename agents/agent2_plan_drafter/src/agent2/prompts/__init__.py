"""Prompts package."""
from pathlib import Path

PROMPTS_DIR = Path(__file__).parent

SYSTEM_PROMPT = (PROMPTS_DIR / "system.md").read_text(encoding="utf-8")
ANALYZE_PROMPT = (PROMPTS_DIR / "analyze.md").read_text(encoding="utf-8")
PLAN_GENERATION_PROMPT = (PROMPTS_DIR / "plan_generation.md").read_text(encoding="utf-8")

__all__ = ["SYSTEM_PROMPT", "ANALYZE_PROMPT", "PLAN_GENERATION_PROMPT"]