"""LiveKit agent definition, with the business state kept provider-independent."""

import re
import inspect

from config.settings import Settings
from src.conversation_manager import ConversationManager
from src.language_detector import LanguageManager
from src.llm_processor import render_system_prompt
from src.logging_setup import get_logger
from src.scope_validator import ScopeValidator
from src.tools import (
    escalate as _escalate,
    get_sales_contact as _get_sales_contact,
    save_lead_info as _save_lead_info,
    schedule_meeting as _schedule_meeting,
    share_resource as _share_resource,
)
from src.storage import save_call

try:
    from livekit.agents import Agent, function_tool
except ImportError:  # Allows offline tests without LiveKit installed.
    def function_tool(func):
        return func

    class Agent:  # type: ignore[no-redef]
        def __init__(self, instructions: str = "", **_: object):
            self.instructions = instructions


class PresaleAgent(Agent):
    def __init__(self, conversation: ConversationManager, settings: Settings):
        self.conversation = conversation
        self.settings = settings
        self.lang = LanguageManager(default=conversation.current_language)
        self.scope = ScopeValidator()
        self.tts_map = getattr(conversation, "tts_map", {})
        self.logger = get_logger(conversation.context.conversation_id)
        super().__init__(instructions=render_system_prompt(conversation.context))

    def refresh_instructions(self) -> str:
        instructions = render_system_prompt(self.conversation.context)
        self.instructions = instructions
        return instructions

    async def on_user_turn_completed(self, turn_ctx, new_message) -> None:
        """Apply language and scope policy before allowing the LLM to answer."""
        text = getattr(new_message, "text_content", "") or ""
        if not text.strip():
            language = self.conversation.current_language
            prompt = (
                "Sorry, I didn't catch that. Could you please repeat?"
                if language == "en"
                else "माफ़ कीजिए, मैं समझ नहीं पाया। कृपया दोबारा कहिए।"
            )
            await self.session.say(prompt)
            self.logger.info("empty_transcript", language=language)
            from livekit.agents import StopResponse

            raise StopResponse()
        decision = self.lang.observe(
            text,
            getattr(new_message, "language", None)
            or getattr(self.conversation, "last_stt_language", None),
        )
        if decision.switched:
            previous = self.conversation.current_language
            self.conversation.record_switch(previous, decision.language, decision.reason)
            self.refresh_instructions()
        self.conversation.add_turn("user", text, decision.language)
        if hasattr(self.conversation, "metrics"):
            self.conversation.metrics.on_metrics(
                {"turns": 1, "switch": {"from": previous, "to": decision.language, "reason": decision.reason}}
                if decision.switched else {"turns": 1}
            )
        self.logger.info("user_turn", language=decision.language, text=text)

        verdict = self.scope.check_input(text, decision.language)
        if not verdict.in_scope:
            self.conversation.context.scope_violations.append(verdict.category or "unknown")
            self.logger.info("scope_redirect", category=verdict.category)
            await self.session.say(verdict.redirect_text or self.scope.redirect_for("off_topic", decision.language))
            from livekit.agents import StopResponse

            raise StopResponse()

        if not is_goodbye(text):
            return
        closing = (
            "Thank you for speaking with VoxAssist. Goodbye!"
            if self.conversation.current_language == "en"
            else "VoxAssist से बात करने के लिए धन्यवाद। नमस्ते!"
        )
        await self.session.say(closing)
        if hasattr(self.conversation, "metrics"):
            save_call(
                self.conversation.context.conversation_id,
                self.conversation.metrics.call_summary(),
                self.conversation.summarize(),
            )
        await self.session.shutdown(drain=True)

    @function_tool
    async def save_lead_info(self, company_size: str, industry: str, current_solution: str, daily_call_volume: str, pain_point: str) -> str:
        return _save_lead_info(self.conversation, company_size=company_size, industry=industry, current_solution=current_solution, daily_call_volume=daily_call_volume, pain_point=pain_point)

    @function_tool
    async def schedule_meeting(self, preferred_day: str, preferred_time: str, contact_name: str, contact_phone_or_email: str) -> str:
        return _schedule_meeting(self.conversation, preferred_day, preferred_time, contact_name, contact_phone_or_email)

    @function_tool
    async def get_sales_contact(self) -> str:
        contact = _get_sales_contact()
        return f"{contact['name']} can be reached at {contact['email']}."

    @function_tool
    async def share_resource(self, topic: str) -> str:
        return f"I’ll note this resource for you: {_share_resource(topic)}"

    @function_tool
    async def escalate(self, reason: str) -> str:
        return _escalate(reason)

    async def llm_node(self, chat_ctx, tools, model_settings):
        """Guard streamed LLM output before it reaches the TTS node."""
        result = super().llm_node(chat_ctx, tools, model_settings)
        if inspect.isawaitable(result):
            result = await result
        buffered = ""
        if hasattr(result, "__aiter__"):
            async for chunk in result:
                text = _chunk_text(chunk)
                if not text:
                    yield chunk
                    continue
                buffered += text
                while True:
                    boundary = re.search(r"[.!?।]\s+", buffered)
                    if not boundary:
                        break
                    sentence, buffered = buffered[:boundary.end()], buffered[boundary.end():]
                    verdict = self.scope.check_output(sentence, self.conversation.current_language)
                    if not verdict.allowed:
                        self.logger.info("output_guard", category=verdict.category, text=sentence)
                        yield verdict.text
                        return
                    self.conversation.add_turn("assistant", sentence, self.conversation.current_language)
                    self.logger.info("assistant_turn", language=self.conversation.current_language, text=sentence)
                    yield sentence
            if buffered:
                verdict = self.scope.check_output(buffered, self.conversation.current_language)
                final_text = verdict.text if not verdict.allowed else buffered
                if not verdict.allowed:
                    self.logger.info("output_guard", category=verdict.category, text=buffered)
                else:
                    self.conversation.add_turn("assistant", final_text, self.conversation.current_language)
                    self.logger.info("assistant_turn", language=self.conversation.current_language, text=final_text)
                yield final_text
        elif isinstance(result, str):
            yield self.scope.check_output(result, self.conversation.current_language).text
        elif result is not None:
            yield result

    async def tts_node(self, text, model_settings):
        """Route speech through the active language without mutating read-only session.tts."""
        selected = self.tts_map.get(self.conversation.current_language)
        if selected is None:
            async for frame in Agent.default.tts_node(self, text, model_settings):
                yield frame
            return
        buffer = ""
        async for part in text:
            buffer += part
            while True:
                boundary = re.search(r"[.!?।]\s+", buffer)
                if not boundary:
                    break
                sentence, buffer = buffer[:boundary.end()], buffer[boundary.end():]
                async for audio in selected.synthesize(sentence):
                    yield audio.frame
        if buffer:
            async for audio in selected.synthesize(buffer):
                yield audio.frame


def _chunk_text(chunk) -> str | None:
    if isinstance(chunk, str):
        return chunk
    text = getattr(chunk, "text", None)
    if text:
        return text
    delta = getattr(chunk, "delta", None)
    return getattr(delta, "content", None) if delta else None


def is_goodbye(text: str) -> bool:
    normalized = re.sub(r"[^a-zA-Z\u0900-\u097F ]", " ", text.lower())
    normalized = " ".join(normalized.split())
    return bool(
        re.search(
            r"(?:^| )(?:goodbye|good bye|bye|thanks bye|thank you bye|see you)(?:$| )",
            normalized,
        )
    )

