"""Conversation state independent of LiveKit and provider implementations."""

from src.models import ConversationContext, Turn


class ConversationManager:
    def __init__(self, context: ConversationContext | None = None):
        self.context = context or ConversationContext()

    @property
    def current_language(self) -> str:
        return self.context.current_language

    def add_turn(self, role: str, text: str, language: str | None = None) -> Turn:
        turn = Turn(
            role=role, text=text.strip(), language=language or self.context.current_language
        )
        self.context.turns.append(turn)
        return turn

    def update_entities(self, values: dict[str, object]) -> None:
        self.context.entities.update({key: value for key, value in values.items() if value is not None})

    def record_switch(self, from_language: str, to_language: str, reason: str) -> None:
        self.context.current_language = to_language
        self.context.language_switches.append(
            {"from": from_language, "to": to_language, "reason": reason}
        )

    def summarize(self) -> str:
        """Return a deterministic local summary; an LLM can replace this later."""
        topics = ", ".join(f"{key}: {value}" for key, value in self.context.entities.items())
        return f"{len(self.context.turns)} turns; entities: {topics or 'none'}"

    def to_dict(self) -> dict:
        return self.context.model_dump(mode="json")

