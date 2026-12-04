"""LiveKit worker entrypoint."""

from config.settings import get_settings
from src.agent import PresaleAgent
from src.livekit_manager import create_session

# LiveKit 1.9 requires plugin registration on the process's main thread.
# Import provider plugins here rather than from prewarm/job threads.
from livekit.plugins import deepgram, openai, sarvam, silero  # noqa: F401


def prewarm(proc) -> None:
    proc.userdata["vad"] = silero.VAD.load()


async def entrypoint(ctx) -> None:
    await ctx.connect()
    settings = get_settings()
    session, conversation = await create_session(ctx, settings)
    await session.start(room=ctx.room, agent=PresaleAgent(conversation, settings))
    await session.generate_reply(
        instructions="Greet the caller briefly in English and Hindi, then ask which language they prefer."
    )


if __name__ == "__main__":
    from livekit import agents

    agents.cli.run_app(
        agents.WorkerOptions(entrypoint_fnc=entrypoint, prewarm_fnc=prewarm)
    )

