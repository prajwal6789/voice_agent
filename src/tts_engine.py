"""Text-to-speech provider factory and language routing metadata."""

import yaml

from config.settings import ROOT_DIR
from config.settings import Settings


def apply_pronunciation(text: str, language: str) -> str:
    """Keep pronunciation transformation conservative until voice QA is available."""
    return text


def build_tts_map(settings: Settings) -> dict[str, object]:
    provider = settings.tts_provider.lower()
    voice_config = yaml.safe_load((ROOT_DIR / "config" / "voices.yaml").read_text(encoding="utf-8"))
    if provider == "openai":
        from livekit.plugins import openai

        return {
            language: openai.TTS(model="gpt-4o-mini-tts", voice="alloy", api_key=settings.openai_api_key)
            for language in ("en", "hi")
        }
    if provider == "sarvam":
        from livekit.plugins import sarvam

        return {
            language: sarvam.TTS(
                target_language_code=voice_config[language]["language_code"],
                model=voice_config[language]["model"],
                speaker=voice_config[language]["speaker"],
                pace=voice_config[language].get("pace", 1.0),
                api_key=settings.sarvam_api_key,
            )
            for language in ("en", "hi")
        }
    raise ValueError(f"Unsupported TTS_PROVIDER: {settings.tts_provider}")

