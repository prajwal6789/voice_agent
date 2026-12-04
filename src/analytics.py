"""In-memory call metrics collector with a serializable summary."""

from dataclasses import dataclass, field
from time import monotonic


@dataclass
class MetricsCollector:
    started: float = field(default_factory=monotonic)
    turns: int = 0
    language_switches: list[dict[str, str]] = field(default_factory=list)
    topic_categories: list[str] = field(default_factory=list)
    scope_redirects: int = 0
    latencies_ms: list[float] = field(default_factory=list)

    def on_metrics(self, event: dict) -> None:
        self.turns += int(event.get("turns", 1))
        if event.get("switch"):
            self.language_switches.append(event["switch"])
        if event.get("category"):
            self.topic_categories.append(event["category"])
        if event.get("scope_redirect"):
            self.scope_redirects += 1
        if event.get("latency_ms") is not None:
            self.latencies_ms.append(float(event["latency_ms"]))

    def call_summary(self) -> dict:
        return {
            "duration_ms": round((monotonic() - self.started) * 1000, 2),
            "turns": self.turns,
            "language_switches": self.language_switches,
            "topic_categories": self.topic_categories,
            "scope_redirects": self.scope_redirects,
            "latency_ms": self.latencies_ms,
        }

