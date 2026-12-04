# Deployment

Build the worker image with `docker build -t voxassist .`, provide the required `.env` values through the host secret manager, and run the container as the non-root `app` user. The worker makes outbound connections to LiveKit and the selected STT, LLM, and TTS providers; it does not require an inbound application port.

Before sharing a project archive, exclude `.env`, `voice/`, `__pycache__/`, `.pytest_cache/`, `data/`, and generated JSONL logs.

