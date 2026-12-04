"""Offline smoke evaluation for explicit and gradual language switching."""

from src.language_detector import LanguageManager


def run() -> int:
    manager = LanguageManager()
    checks = [
        manager.observe("Hindi mein baat karo").language == "hi",
        manager.observe("English please").language == "en",
    ]
    print(f"language_cases={len(checks)} failures={checks.count(False)}")
    return 0 if all(checks) else 1


if __name__ == "__main__":
    raise SystemExit(run())
