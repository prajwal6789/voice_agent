from config.settings import Settings
from src.llm_processor import render_system_prompt
from src.models import ConversationContext


def test_prompt_contains_language_and_no_pricing_claims():
    prompt = render_system_prompt(ConversationContext(current_language="hi"))
    assert "Hindi" in prompt
    assert "Never invent prices" in prompt
    assert "VoxAssist" in prompt


def test_openai_factory_fails_with_actionable_message_when_plugin_missing():
    settings = Settings(llm_provider="openai", openai_api_key="test")
    try:
        from livekit.plugins import openai  # noqa: F401
    except ImportError:
        import pytest

        with pytest.raises(RuntimeError, match="OpenAI LiveKit plugin"):
            from src.llm_processor import build_llm

            build_llm(settings)

