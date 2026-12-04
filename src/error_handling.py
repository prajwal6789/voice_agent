"""Reusable provider retry and localized low-confidence response helpers."""

import asyncio
from collections.abc import Awaitable, Callable
from typing import TypeVar

T = TypeVar("T")


async def retry_once(operation: Callable[[], Awaitable[T]], *, delay_seconds: float = 0.1) -> T:
    """Retry one transient provider operation exactly once."""
    try:
        return await operation()
    except Exception:
        await asyncio.sleep(delay_seconds)
        return await operation()


def repeat_prompt(language: str = "en") -> str:
    return (
        "Sorry, I didn't catch that. Could you please repeat?"
        if not language.startswith("hi")
        else "माफ़ कीजिए, मैं समझ नहीं पाया। कृपया दोबारा कहिए।"
    )
