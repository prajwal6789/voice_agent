"""Speech-to-text provider factory."""

from config.settings import Settings


def build_stt(settings: Settings):
    provider = settings.stt_provider.lower()
    if provider == "deepgram":
        from livekit.plugins import deepgram

        return deepgram.STT(model="nova-3", language="multi", api_key=settings.deepgram_api_key)
    if provider == "sarvam":
        from livekit.plugins import sarvam

        return sarvam.STT(language="unknown", api_key=settings.sarvam_api_key)
    if provider == "openai":
        from livekit.plugins import openai

        return openai.STT(model="gpt-4o-mini-transcribe", api_key=settings.openai_api_key)
    raise ValueError(f"Unsupported STT_PROVIDER: {settings.stt_provider}")

