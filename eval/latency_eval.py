"""Report local validator timing; provider latency requires a live run."""

from time import perf_counter

from src.scope_validator import ScopeValidator


def run() -> int:
    validator = ScopeValidator()
    started = perf_counter()
    for _ in range(1000):
        validator.check_input("What integrations do you support?")
    elapsed_ms = (perf_counter() - started) * 1000
    print(f"scope_checks=1000 total_ms={elapsed_ms:.2f} avg_ms={elapsed_ms / 1000:.4f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(run())
