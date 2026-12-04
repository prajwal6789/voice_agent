# Metrics report

## Current baseline

Measured locally on 2026-12-03:

- Scope cases: 116, failures: 0.
- Scope gate: 1,000 checks, average 0.4178 ms in the latest run.
- Provider latency: not yet measured in this report. A live run must record STT final, LLM first token, TTS first byte, and end-to-end p50/p95 values.

Run `python -m eval.latency_eval` to repeat the deterministic baseline.
