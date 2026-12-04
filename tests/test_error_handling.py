import asyncio

from src.error_handling import repeat_prompt, retry_once


def test_retry_once_retries_transient_failure():
    attempts = 0

    async def operation():
        nonlocal attempts
        attempts += 1
        if attempts == 1:
            raise RuntimeError("temporary")
        return "ok"

    assert asyncio.run(retry_once(operation)) == "ok"
    assert attempts == 2


def test_repeat_prompt_is_localized():
    assert "repeat" in repeat_prompt("en").lower()
    assert "दोबारा" in repeat_prompt("hi")
