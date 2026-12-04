"""Typed environment and YAML configuration loading."""

from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml
from dotenv import load_dotenv
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT_DIR = Path(__file__).resolve().parent.parent
load_dotenv(ROOT_DIR / ".env")


class Settings(BaseSettings):
    """Runtime settings; provider secrets are optional for offline tests."""

    model_config = SettingsConfigDict(env_file=str(ROOT_DIR / ".env"), extra="ignore")

    livekit_url: str = ""
    livekit_api_key: str = ""
    livekit_api_secret: str = ""
    sarvam_api_key: str = ""
    deepgram_api_key: str = ""
    anthropic_api_key: str = ""
    openai_api_key: str = ""
    eleven_api_key: str = ""
    scenario: str = Field(default="presale", validation_alias="SCENARIO")
    stt_provider: str = Field(default="sarvam", validation_alias="STT_PROVIDER")
    llm_provider: str = Field(default="openai", validation_alias="LLM_PROVIDER")
    tts_provider: str = Field(default="sarvam", validation_alias="TTS_PROVIDER")
    openai_model: str = Field(default="gpt-4o-mini", validation_alias="OPENAI_MODEL")
    anthropic_model: str = Field(default="claude-3-5-haiku-latest", validation_alias="ANTHROPIC_MODEL")
    log_level: str = Field(default="INFO", validation_alias="LOG_LEVEL")
    data_dir: Path = ROOT_DIR / "data"


@lru_cache
def get_settings() -> Settings:
    return Settings()


def load_scenario(name: str | None = None) -> dict[str, Any]:
    """Load a scenario YAML file, rejecting missing or malformed scenarios."""
    scenario_name = name or get_settings().scenario
    path = ROOT_DIR / "config" / "scenarios" / f"{scenario_name}_config.yaml"
    if not path.is_file():
        raise FileNotFoundError(f"Unknown scenario: {scenario_name} ({path})")
    with path.open(encoding="utf-8") as handle:
        data = yaml.safe_load(handle) or {}
    if not isinstance(data, dict):
        raise ValueError(f"Scenario must contain a YAML mapping: {path}")
    return data

