"""Domain models shared by the agent, validators, and persistence layers."""

from datetime import datetime, timezone
from typing import Any, Literal
from uuid import uuid4

from pydantic import BaseModel, Field

Language = Literal["en", "hi"]


class Turn(BaseModel):
    role: Literal["user", "assistant", "system"]
    text: str
    language: str = "en"
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class LanguageDecision(BaseModel):
    language: str
    switched: bool = False
    reason: str = "default"
    confidence: float = 0.0


class ScopeResult(BaseModel):
    in_scope: bool
    category: str | None = None
    redirect_text: str | None = None
    matched_pattern: str | None = None


class OutputVerdict(BaseModel):
    allowed: bool
    text: str
    category: str | None = None
    matched_pattern: str | None = None


class LatencySample(BaseModel):
    stt_ms: float | None = None
    llm_first_token_ms: float | None = None
    tts_first_byte_ms: float | None = None
    end_to_end_ms: float | None = None


class ConversationContext(BaseModel):
    conversation_id: str = Field(default_factory=lambda: str(uuid4()))
    current_language: str = "en"
    turns: list[Turn] = Field(default_factory=list)
    entities: dict[str, Any] = Field(default_factory=dict)
    scope_violations: list[str] = Field(default_factory=list)
    latency_ms: list[LatencySample] = Field(default_factory=list)
    meeting_requested: bool = False
    language_switches: list[dict[str, str]] = Field(default_factory=list)

