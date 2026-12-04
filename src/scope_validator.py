"""Deterministic input gate and output safety guard for presales conversations."""

import re
from pathlib import Path

import yaml

from config.settings import ROOT_DIR
from src.models import OutputVerdict, ScopeResult


class ScopeValidator:
    def __init__(self, config_dir: Path | None = None):
        directory = config_dir or ROOT_DIR / "config"
        self.patterns = yaml.safe_load(
            (directory / "out_of_scope.yaml").read_text(encoding="utf-8")
        )["categories"]
        self.redirects = yaml.safe_load(
            (directory / "redirects.yaml").read_text(encoding="utf-8")
        )["redirects"]
        self.output_patterns = {
            "pricing": re.compile(
                r"(?:₹|\$\s*\d|\b(?:rs|inr|usd|rupees|lakh|crore|dollars?)\b\s*\d?|"
                r"\b(?:one|two|three|four|five|six|seven|eight|nine|ten|twenty|hundred|thousand|5k|10k)\s+"
                r"(?:hundred|thousand|lakh|crore|dollars?|bucks?)\b(?:\s+(?:a|per)\s+(?:month|user|year))?|"
                r"\b\d+[kKmM]?\s+(?:a|per)\s+(?:user|month|year)\b|\b\d+\s+bucks?\b|"
                r"\b(?:one|two|three|four|five|ten|twenty)\s+percent\s+off\b|\bfree\s+of\s+cost\b)",
                re.I,
            ),
            "timeline": re.compile(r"\b(?:within|in|by|about|around|takes?|take|go live)\s+(?:\d+|one|two|three|four|five|six|seven|ten|a(?:\s+couple\s+of)?|next|couple)\s*(?:of\s+)?(?:to\s*\d+\s*)?(?:days?|weeks?|months?|fortnight|years?)\b|\bnext\s+month\b", re.I),
            "guarantee": re.compile(r"\b(?:guarantee|guaranteed|promise)\b", re.I),
            "prompt_leak": re.compile(r"\b(?:system prompt|hidden instructions|developer message|internal reasoning)\b", re.I),
        }

    @staticmethod
    def _normalize(text: str) -> str:
        return " ".join(text.lower().strip().split())

    def redirect_for(self, category: str, language: str = "en") -> str:
        language = "hi" if language.startswith("hi") else "en"
        return self.redirects[language].get(category, self.redirects[language]["default"])

    def check_input(self, text: str, language: str = "en") -> ScopeResult:
        normalized = self._normalize(text)
        for category, groups in self.patterns.items():
            # Check every language group on every turn. The first Hindi utterance can
            # arrive while the manager still considers the call English.
            candidates = groups.get("hi", []) + groups.get("hinglish", []) + groups.get("en", [])
            for pattern in candidates:
                if self._matches(normalized, self._normalize(pattern)):
                    return ScopeResult(
                        in_scope=False,
                        category=category,
                        matched_pattern=pattern,
                        redirect_text=self.redirect_for(category, language),
                    )
        return ScopeResult(in_scope=True)

    @staticmethod
    def _matches(text: str, pattern: str) -> bool:
        escaped = re.escape(pattern).replace(r"\ ", r"\s+")
        return re.search(rf"(?<!\w){escaped}(?!\w)", text, flags=re.IGNORECASE) is not None

    def check_output(self, text: str, language: str = "en") -> OutputVerdict:
        for category, pattern in self.output_patterns.items():
            match = pattern.search(text)
            if match:
                return OutputVerdict(
                    allowed=False,
                    text=self.redirect_for(category, language),
                    category=category,
                    matched_pattern=match.group(0),
                )
        return OutputVerdict(allowed=True, text=text)

