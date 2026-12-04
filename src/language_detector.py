"""Conservative English/Hindi detection and turn-based switch policy."""

import re

from src.models import LanguageDecision

DEVANAGARI_RE = re.compile(r"[\u0900-\u097F]")
ROMANIZED_HINDI = {
    "aap", "ap", "baat", "chahiye", "hai", "hain", "ho", "ka", "karna", "karo",
    "kya", "mein", "mujhe", "nahi", "nahin", "paisa", "sakte", "toh",
    "wala", "wali", "yeh", "ye", "aapki", "kaise", "kitna", "din",
}


def detect_script(text: str) -> str:
    chars = [char for char in text if not char.isspace()]
    if chars and sum(bool(DEVANAGARI_RE.fullmatch(char)) for char in chars) / len(chars) >= 0.25:
        return "hi"
    return "en"


def parse_explicit_command(text: str) -> str | None:
    normalized = text.lower().strip()
    if any(phrase in normalized for phrase in ("speak hindi", "hindi mein", "hindi me", "हिंदी")):
        return "hi"
    if any(phrase in normalized for phrase in ("speak english", "english please", "अंग्रेज़ी", "अंग्रेजी")):
        return "en"
    return None


class LanguageManager:
    def __init__(self, default: str = "en", switch_after: int = 2):
        self.current_language = default
        self.switch_after = switch_after
        self._candidate: str | None = None
        self._candidate_count = 0

    def observe(self, text: str, stt_lang: str | None = None) -> LanguageDecision:
        explicit = parse_explicit_command(text)
        if explicit:
            return self._apply(explicit, "explicit command", 1.0)

        script = detect_script(text)
        words = set(re.findall(r"[a-zA-Z]+", text.lower()))
        romanized_hits = len(words & ROMANIZED_HINDI)
        detected = "hi" if script == "hi" or romanized_hits >= 2 else "en"
        if stt_lang and stt_lang.lower().startswith("hi") and len(text.split()) >= 2:
            detected = "hi"

        # A long, unambiguous turn can switch immediately; short turns need two signals.
        if detected != self.current_language and (len(text.split()) > 5 and romanized_hits >= 2):
            return self._apply(detected, "long Hindi turn", 0.9)
        if detected == self._candidate:
            self._candidate_count += 1
        else:
            self._candidate, self._candidate_count = detected, 1
        if detected != self.current_language and self._candidate_count >= self.switch_after:
            return self._apply(detected, "consecutive turns", 0.8)
        return LanguageDecision(language=self.current_language, confidence=0.6, reason="held")

    def _apply(self, language: str, reason: str, confidence: float) -> LanguageDecision:
        switched = language != self.current_language
        self.current_language = language
        self._candidate = None
        self._candidate_count = 0
        return LanguageDecision(language=language, switched=switched, reason=reason, confidence=confidence)

