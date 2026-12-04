# VoxAssist Multilingual Presale Voicebot

LiveKit Agents worker for English/Hindi presales conversations, using Sarvam STT/TTS and OpenAI or Anthropic LLMs.

## Run locally

```powershell
python -m pip install -r requirements.txt
Copy-Item .env.example .env
# add provider keys to .env
python -m src.main console
```

The worker starts only when `src.main` is run directly. Say “goodbye” to end the active session; press `Ctrl+C` to stop the worker.

## Safety boundaries

The input scope gate redirects pricing, discounts, timelines, competitor comparisons, legal requests, prompt injection, and unrelated questions. Product facts are loaded only from `config/knowledge/presale_knowledge_sheet.yaml`.

## Repository hygiene

Do not commit `.env`, provider keys, `voice/`, `__pycache__/`, `.pytest_cache/`, `data/`, or generated logs. Use `.env.example` as the shareable configuration template.

