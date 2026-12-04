"""LiveKit session construction kept behind one integration boundary."""

from config.settings import Settings
from src.conversation_manager import ConversationManager
from src.llm_processor import build_llm
from src.stt_engine import build_stt
from src.tts_engine import build_tts_map
from src.models import ConversationContext
from src.analytics import MetricsCollector
from src.storage import save_call


async def create_session(ctx, settings: Settings):
    try:
        from livekit.agents import AgentSession
    except ImportError as exc:
        raise RuntimeError("LiveKit Agents is not installed; install requirements.txt") from exc

    conversation = ConversationManager(ConversationContext())
    conversation.metrics = MetricsCollector()
    conversation.last_stt_language = None
    tts_map = build_tts_map(settings)
    conversation.tts_map = tts_map
    session = AgentSession(
        stt=build_stt(settings),
        llm=build_llm(settings),
        tts=tts_map[conversation.current_language],
        vad=ctx.proc.userdata.get("vad") if getattr(ctx, "proc", None) else None,
    )

    def on_user_input_transcribed(event) -> None:
        conversation.last_stt_language = getattr(event, "language", None)

    def on_close(*_args) -> None:
        save_call(
            conversation.context.conversation_id,
            conversation.metrics.call_summary(),
            conversation.summarize(),
        )

    try:
        session.on("user_input_transcribed", on_user_input_transcribed)
        session.on("close", on_close)
    except (AttributeError, TypeError):
        pass
    return session, conversation

