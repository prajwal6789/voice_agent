"""LLM construction and prompt rendering.

Provider imports are intentionally lazy: unit tests and configuration checks do not
need the LiveKit plugins installed.
"""

from pathlib import Path
from typing import Any

import yaml

from config.settings import ROOT_DIR, Settings, load_scenario


def _knowledge_sheet() -> dict[str, Any]:
    path = ROOT_DIR / "config" / "knowledge" / "presale_knowledge_sheet.yaml"
    with path.open(encoding="utf-8") as handle:
        return yaml.safe_load(handle) or {}


def render_system_prompt(ctx: Any, scenario: dict[str, Any] | None = None) -> str:
    """Render the system prompt from controlled local facts only."""
    scenario = scenario or load_scenario()
    prompt_path = ROOT_DIR / "config" / scenario["system_prompt"]
    template = prompt_path.read_text(encoding="utf-8")
    language = getattr(ctx, "current_language", "en")
    entities = getattr(ctx, "entities", {})
    return template.format(
        current_language="Hindi" if language == "hi" else "English",
        knowledge_sheet=yaml.safe_dump(_knowledge_sheet(), sort_keys=False),
        entities_so_far=yaml.safe_dump(entities, sort_keys=False) if entities else "none",
    )


def build_llm(settings: Settings):
    provider = settings.llm_provider.lower()
    if provider == "openai":
        try:
            from livekit.plugins import openai
        except ImportError as exc:
            raise RuntimeError(
                "OpenAI LiveKit plugin is not installed. Run: "
                "pip install 'livekit-agents[openai]~=1.8'"
            ) from exc
        return openai.responses.LLM(model=settings.openai_model, api_key=settings.openai_api_key)
    if provider == "anthropic":
        try:
            from livekit.plugins import anthropic
        except ImportError as exc:
            raise RuntimeError("Anthropic LiveKit plugin is not installed") from exc
        return anthropic.LLM(model=settings.anthropic_model, api_key=settings.anthropic_api_key)
    raise ValueError(f"Unsupported LLM_PROVIDER: {settings.llm_provider}")

