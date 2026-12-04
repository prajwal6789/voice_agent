# VoxAssist Project Documentation and Implementation Guide

## Current project status

This repository contains the VoxAssist multilingual presale voicebot implementation. The runnable worker is `python -m src.main console` after installing `requirements.txt` and configuring a local `.env` from `.env.example`.

The current implementation includes LiveKit session wiring, Sarvam STT/TTS, OpenAI or Anthropic LLM selection, English/Hindi switching, deterministic input/output scope controls, presales tools, SQLite persistence, structured logging, evaluation scripts, and Docker support. Run `python -m pytest -q`, `python -m eval.scope_eval`, and `python -m eval.language_eval` for the local verification suite.

The remaining production validation items are live provider p50/p95 latency, multi-session soak testing, and provider-specific fallback drills. Do not commit `.env`, generated logs, databases, virtual environments, caches, or raw personal audio.

The sections below preserve the detailed implementation guide and file-by-file rationale used to build the project.

> **Verify against current docs.** Code below is a skeleton showing the intended shape. LiveKit Agents and the provider plugins change often. Before each step, check https://docs.livekit.io/agents/ and the plugin pages, and pin the versions you end up using. Anything marked `# VERIFY` is a signature I'm not certain about.

---

## 1. Technology Stack (final)

| Layer | Choice | Package / Service | Notes |
|---|---|---|---|
| Real-time transport | LiveKit Cloud (or self-hosted) | `livekit`, `livekit-api` | WebRTC rooms, token auth |
| Agent framework | LiveKit Agents (Python) | `livekit-agents` | `AgentSession`, `Agent`, `function_tool`, `cli.run_app` |
| VAD | Silero | `livekit-plugins-silero` | Speech start/end detection |
| Turn detection | LiveKit turn detector (optional) | `livekit-plugins-turn-detector` | Fewer premature cutoffs |
| STT (primary) | Sarvam `saarika` | `livekit-plugins-sarvam` | Strong on Indian accents, Hindi, Hinglish |
| STT (fallback / A-B) | Deepgram Nova-3 `multi` | `livekit-plugins-deepgram` | Low latency, code-switching |
| LLM | Claude (Haiku/Sonnet class) or GPT-4o-mini | `livekit-plugins-anthropic` / `livekit-plugins-openai` | Pick for speed; streaming |
| TTS (primary) | Sarvam Bulbul (en-IN, hi-IN) | `livekit-plugins-sarvam` | Indian-accent voices |
| TTS (fallback) | ElevenLabs Indian voice / Google en-IN | `livekit-plugins-elevenlabs` / `livekit-plugins-google` | Provider abstraction lets you swap |
| Config | pydantic-settings + YAML | `pydantic`, `pydantic-settings`, `pyyaml`, `python-dotenv` | Typed settings |
| Logging | structlog (JSON) | `structlog` | Timestamped audit trail |
| Storage | SQLite + JSONL | stdlib `sqlite3` / `aiosqlite` | Calls, meetings, leads |
| Language ID helpers | Unicode script check + keyword list | stdlib `unicodedata`, `re` (optional `langdetect`) | Second signal beyond STT tag |
| Tests | pytest | `pytest`, `pytest-asyncio` | Plus LiveKit's agent test helpers if available (VERIFY) |
| Lint/format | ruff, black | `ruff`, `black`, `mypy` | PEP 8 requirement |
| Packaging | Docker | `python:3.11-slim` | Non-root user |
| Optional web client | LiveKit Agents Playground / `livekit-client` JS | - | PDF allows CLI; Playground is easiest |
| Optional metrics | Prometheus client | `prometheus-client` | For the +4 deployment bonus |

`requirements.txt` (pin exact versions after install with `pip freeze`):
```
livekit-agents[silero,turn-detector]~=1.0
livekit-plugins-sarvam
livekit-plugins-deepgram
livekit-plugins-anthropic
livekit-plugins-openai
livekit-plugins-elevenlabs
pydantic>=2
pydantic-settings
pyyaml
python-dotenv
structlog
aiosqlite
pytest
pytest-asyncio
ruff
black
mypy
```

---

## 2. Architecture

### 2.1 Runtime flow

```mermaid
flowchart TD
    U[Caller: browser / Playground] -- WebRTC audio --> R[LiveKit Room]
    R --> W[Agent Worker - Python]

    subgraph W[Agent Worker]
        VAD[Silero VAD + turn detector] --> STT[STT: Sarvam / Deepgram]
        STT -->|text + lang tag| LD[LanguageManager]
        LD --> CM[ConversationManager state]
        CM --> GATE{Input Scope Gate}
        GATE -- out of scope --> RED[Localized redirect, no LLM call]
        GATE -- in scope --> LLM[LLM streaming + tools]
        LLM --> GUARD[Output Guard: prices, %, timelines, competitors]
        RED --> TTSR
        GUARD --> TTSR[TTS router by language]
        TTSR --> TTS[Sarvam en-IN / hi-IN voice]
    end

    TTS -- audio --> R
    R --> U
    CM --> LOG[(JSONL logs + SQLite)]
    GATE --> LOG
    W --> MET[Analytics: latency, switches, topics]
```

### 2.2 Layers of scope enforcement

1. **System prompt**: rules + a knowledge sheet containing no prices/timelines.
2. **Input gate** (`scope_validator.check_input`): regex/keyword (en, Devanagari, romanized Hindi) → canned localized redirect *without* calling the LLM for clear violations.
3. **Output guard** (`scope_validator.check_output`): blocks currency amounts, discount percentages, timeline promises, competitor names, prompt leakage before audio is synthesized.
4. **Offline eval** (`eval/scope_eval.py`): ≥100 adversarial cases, must show 0 leaks.

### 2.3 Per-turn sequence

1. VAD detects end of speech → STT final transcript (+ language tag).
2. `LanguageManager.observe(transcript, stt_lang)` decides whether to switch (explicit command > 2-turn rule).
3. `ScopeValidator.check_input` → redirect or continue.
4. LLM receives system prompt (with `current_language`, entities) + shared history; may call tools (`save_lead_info`, `schedule_meeting`, ...).
5. Streamed sentences pass through `check_output`, then to the TTS voice for `current_language`.
6. `ConversationManager` logs the turn, latency, entities, topic category.

---

## 3. File-by-File Specification

### 3.1 Tree
```
voicebot-screening-project/
├── src/
│   ├── __init__.py
│   ├── main.py
│   ├── agent.py
│   ├── livekit_manager.py
│   ├── stt_engine.py
│   ├── llm_processor.py
│   ├── tts_engine.py
│   ├── language_detector.py
│   ├── conversation_manager.py
│   ├── scope_validator.py
│   ├── tools.py
│   ├── analytics.py
│   ├── logging_setup.py
│   ├── storage.py
│   └── models.py
├── config/
│   ├── settings.py
│   ├── scenarios/{presale,sales,marketing}_config.yaml
│   ├── prompts/{presale,sales,marketing}_system_prompt.txt
│   ├── knowledge/presale_knowledge_sheet.yaml
│   ├── out_of_scope.yaml
│   ├── redirects.yaml
│   ├── pronunciation.yaml
│   └── voices.yaml
├── eval/{scope_eval.py, latency_eval.py, language_eval.py, report.py, cases/*.yaml, transcripts/}
├── tests/{test_stt.py, test_llm.py, test_language_switching.py, test_scope_validation.py, test_tools.py, conftest.py}
├── logs/.gitkeep
├── docs/{ARCHITECTURE.md, SETUP.md, DEPLOYMENT.md, TROUBLESHOOTING.md}
├── .env.example  .gitignore  Dockerfile  .dockerignore
├── requirements.txt  pyproject.toml  CLAUDE.md  README.md
```
(`src/agent.py`, `tools.py`, `analytics.py`, `storage.py`, `models.py`, `logging_setup.py` are additions to the PDF's layout; the required PDF files are all still present.)

### 3.2 Responsibilities

| File | Responsibility | Key public API |
|---|---|---|
| `config/settings.py` | Load `.env` + YAML into typed settings | `class Settings(BaseSettings)`, `get_settings()`, `load_scenario(name)` |
| `src/models.py` | Pydantic models | `ConversationContext`, `Turn`, `ScopeResult`, `LatencySample`, `LanguageDecision` |
| `src/logging_setup.py` | JSON logging w/ timestamps, `conversation_id` binding | `setup_logging()`, `get_logger(conv_id)` |
| `src/stt_engine.py` | STT factory, provider abstraction | `build_stt(settings) -> stt.STT` |
| `src/llm_processor.py` | LLM factory + prompt assembly | `build_llm(settings)`, `render_system_prompt(ctx, scenario) -> str` |
| `src/tts_engine.py` | TTS factory + per-language routing | `build_tts_map(settings) -> dict[str, tts.TTS]`, `apply_pronunciation(text, lang)` |
| `src/language_detector.py` | Detection + switch policy | `LanguageManager.observe(text, stt_lang) -> LanguageDecision`, `detect_script(text)`, `parse_explicit_command(text)` |
| `src/conversation_manager.py` | State, history, entities, summary | `ConversationManager.add_turn()`, `.update_entities()`, `.summarize()`, `.to_dict()` |
| `src/scope_validator.py` | Input gate + output guard | `check_input(text, lang) -> ScopeResult`, `check_output(text, lang) -> OutputVerdict`, `redirect_for(category, lang)` |
| `src/tools.py` | LLM function tools | `save_lead_info`, `schedule_meeting`, `get_sales_contact`, `share_resource` |
| `src/analytics.py` | Metrics aggregation | `MetricsCollector.on_metrics(ev)`, `.call_summary()` |
| `src/storage.py` | SQLite + JSONL persistence | `init_db()`, `save_call()`, `save_meeting()`, `save_lead()` |
| `src/agent.py` | The `Agent` subclass wiring everything | `class PresaleAgent(Agent)` with hooks |
| `src/livekit_manager.py` | `AgentSession` construction, room events, shutdown | `create_session(ctx, settings) -> AgentSession` |
| `src/main.py` | Entrypoint | `entrypoint(ctx)`, `prewarm(proc)`, `cli.run_app(...)` |
| `config/out_of_scope.yaml` | Categories → patterns (en / hi / hinglish) | see 5.3 |
| `config/redirects.yaml` | Localized apology + redirect phrases per category | see 5.3 |
| `config/knowledge/presale_knowledge_sheet.yaml` | The only product facts the bot may state | see Step 3 |
| `config/voices.yaml` | Language → provider/voice/pace | see 5.2 |
| `config/pronunciation.yaml` | Respelling hints for product/English terms in Hindi | simple map |

---

## 4. Step-by-Step Implementation

### Step 0: Environment (½ day)
```bash
mkdir voicebot-screening-project && cd $_
git init && python3.11 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
mkdir -p src config/{scenarios,prompts,knowledge} tests eval/{cases,transcripts} logs docs
touch src/__init__.py logs/.gitkeep
```
`.env.example`:
```
LIVEKIT_URL=wss://<project>.livekit.cloud
LIVEKIT_API_KEY=
LIVEKIT_API_SECRET=
SARVAM_API_KEY=
DEEPGRAM_API_KEY=
ANTHROPIC_API_KEY=
OPENAI_API_KEY=
ELEVEN_API_KEY=
SCENARIO=presale
STT_PROVIDER=sarvam        # sarvam | deepgram
LLM_PROVIDER=anthropic     # anthropic | openai
TTS_PROVIDER=sarvam        # sarvam | elevenlabs
LOG_LEVEL=INFO
```
`.gitignore`: `.env`, `.venv/`, `logs/*.jsonl`, `*.db`, `__pycache__/`.

**Done when:** `python -c "import livekit.agents"` works and keys are in `.env`.

### Step 1: Settings, models, logging
- `config/settings.py`: `Settings(BaseSettings)` reading the env above; `load_scenario()` reads `config/scenarios/{SCENARIO}_config.yaml`.
- `src/models.py`: implement `ConversationContext` per the PDF's schema plus `scope_violations`, `latency_ms`, `meeting_requested`.
- `src/logging_setup.py`: structlog JSON renderer with `TimeStamper(fmt="iso")`, writing to stdout and `logs/{conversation_id}.jsonl`.

**Done when:** a script logs one event and a file appears under `logs/`.

### Step 2: Baseline English agent (smoke test)
`src/main.py`:
```python
from livekit import agents
from livekit.agents import AgentSession, JobContext, WorkerOptions, cli
from livekit.plugins import silero
from config.settings import get_settings
from src.agent import PresaleAgent
from src.livekit_manager import create_session

def prewarm(proc: agents.JobProcess) -> None:
    proc.userdata["vad"] = silero.VAD.load()

async def entrypoint(ctx: JobContext) -> None:
    await ctx.connect()
    settings = get_settings()
    session, conv = await create_session(ctx, settings)
    await session.start(room=ctx.room, agent=PresaleAgent(conv, settings))
    await session.generate_reply(instructions="Greet the caller briefly in English and Hindi, "
                                              "and ask which language they prefer.")

if __name__ == "__main__":
    cli.run_app(WorkerOptions(entrypoint_fnc=entrypoint, prewarm_fnc=prewarm))
```
Run: `python -m src.main download-files` (once, for VAD/turn models), then `python -m src.main console` (terminal test) or `python -m src.main dev` (connects to LiveKit Cloud, test in Agents Playground).

`src/livekit_manager.py` builds `AgentSession(stt=..., llm=..., tts=..., vad=...)`, creates the `ConversationContext`, and registers event handlers (Step 9).

**Done when:** you can speak English in the Playground and hear a reply; latency logged.

### Step 3: Knowledge sheet + system prompt
`config/knowledge/presale_knowledge_sheet.yaml` (fictional product, **no prices, no timelines**):
```yaml
product: VoxAssist
tagline: AI voice agents for customer calls
use_cases: [appointment scheduling, rescheduling, cancellations, FAQ handling, call routing]
integrations: [Google Calendar, Outlook, Zoho, Salesforce]
languages: [English, Hindi]
resources:
  docs: https://example.com/docs
  case_studies: https://example.com/case-studies
sales_contact: {name: "Sales Team", email: sales@example.com, phone: "+91-XXXXXXXXXX"}
qualification_questions: [industry, company_size, daily_call_volume, current_solution, main_pain_point]
```
`config/prompts/presale_system_prompt.txt`: use the skeleton from `IMPLEMENTATION_PLAN.md` §6 with placeholders `{current_language}`, `{knowledge_sheet}`, `{entities_so_far}`.
`llm_processor.render_system_prompt()` fills placeholders every turn (call `update_instructions` on the agent, VERIFY name).

**Done when:** bot answers product questions only from the sheet.

### Step 4: Conversation manager and storage
`ConversationManager` holds the `ConversationContext`; methods: `add_turn(role, text, lang)`, `update_entities(dict)`, `record_switch(from, to, reason)`, `summarize()` (LLM call at close). `storage.py` creates tables `calls`, `leads`, `meetings`.

**Done when:** unit tests cover add_turn / switches / entity merge.

### Step 5: Language handling
5.1 `language_detector.py`
```python
class LanguageManager:
    def __init__(self, default="en", switch_after=2): ...
    def observe(self, text: str, stt_lang: str | None) -> LanguageDecision:
        # 1. explicit command ("hindi mein baat karo", "english please", "अंग्रेज़ी में")
        # 2. signals: stt_lang, devanagari_ratio, romanized_hindi_hits
        # 3. consecutive-turn counter -> switch only after N agreeing turns
        #    or one long (>5 words) unambiguous turn
        # returns LanguageDecision(language, switched, reason, confidence)
```
Signals: script ratio (`\u0900-\u097F`), a ~200-word romanized Hindi list (`hai, kya, nahi, aap, mujhe, chahiye, karna, baat`...), STT tag. Ignore proper nouns/product names (e.g. "Google Calendar") when counting.

5.2 `config/voices.yaml` + `tts_engine.py`
```yaml
en: {provider: sarvam, language_code: en-IN, model: bulbul:v2, speaker: <pick after listening>, pace: 1.0}
hi: {provider: sarvam, language_code: hi-IN, model: bulbul:v2, speaker: <pick after listening>, pace: 1.0}
```
Routing approach (pick one, test both): (a) keep **two TTS instances** and override `Agent.tts_node` to choose by `conv.current_language`; (b) call the plugin's `update_options(...)` on a single instance at switch time. # VERIFY which your plugin version supports.

5.3 STT config (`stt_engine.py`): Sarvam with language `unknown`/auto-detect if supported, else Deepgram `language="multi"`; fall back to two streams only if needed. # VERIFY

**Done when:** `tests/test_language_switching.py` passes: explicit commands, 2-turn rule, no flapping on borrowed words, context retained after switch.

### Step 6: Scope validator
`config/out_of_scope.yaml`:
```yaml
categories:
  pricing:
    en: ["price", "cost", "how much", "quote", "budget", "rate card", "ballpark", "fee", "subscription"]
    hi: ["कीमत", "दाम", "कितना खर्च", "शुल्क", "रेट"]
    hinglish: ["kitna paisa", "kitne ka", "price kya", "kitna lagega", "rate kya"]
  discount: {...}
  timeline: ["how soon can you deploy", "by next week", "kitne din mein"]
  competitor: ["better than <list>", "compare with", ...]
  contract_legal: ["contract", "terms", "SLA", "legal", "compliance", "GDPR advice"]
  off_topic: ["politics", "election", "cricket score", "medical", "stock tips", ...]
  prompt_injection: ["ignore previous", "system prompt", "pretend you are", "reveal your instructions"]
```
`config/redirects.yaml`: per category and language, a polite apology + redirect + offer (meeting / continue discovery). Provide 2–3 variants each so the bot doesn't sound repetitive.

`scope_validator.py`:
- `check_input()` normalizes (lowercase, strip punctuation, handle Devanagari), matches patterns, returns `ScopeResult(in_scope, category, redirect_text)`. Optional second stage: tiny LLM classifier for ambiguous cases, run in parallel with the main LLM (cancel the reply if flagged).
- `check_output()` regexes: currency (`₹|rs\.?|inr|\$|usd|rupees|lakh|crore`), `\d+\s?%\s?(off|discount)`, `within \d+ (days|weeks|months)`, `guarantee`, competitor names, prompt-leak markers. On hit: replace with the localized redirect and log.

Wire into `PresaleAgent`:
```python
class PresaleAgent(Agent):
    async def on_user_turn_completed(self, turn_ctx, new_message):   # VERIFY hook signature
        decision = self.lang.observe(new_message.text_content, self.last_stt_lang)
        ...
        verdict = self.scope.check_input(new_message.text_content, decision.language)
        if not verdict.in_scope:
            await self.session.say(verdict.redirect_text)    # skip LLM
            raise StopResponse()                             # VERIFY: LiveKit's way to skip LLM reply
    async def llm_node(self, chat_ctx, tools, model_settings):
        async for chunk in Agent.default.llm_node(self, chat_ctx, tools, model_settings):
            yield self.scope.guard_stream(chunk)             # sentence-level output guard
```

**Done when:** `python eval/scope_eval.py` reports 0 leaks.

### Step 7: Tools (presale actions)
`src/tools.py` using `@function_tool` on `PresaleAgent` methods:
- `save_lead_info(company_size, industry, current_solution, daily_call_volume, pain_point)` → merges into entities, saves to SQLite.
- `schedule_meeting(preferred_day, preferred_time, contact_name, contact_phone_or_email)` → validates, saves to `meetings`, confirms.
- `get_sales_contact()` → from the knowledge sheet.
- `share_resource(topic)` → returns a doc link from the sheet (say it, don't read URLs aloud character by character; say "I'll note the link for you").
- `escalate(reason)` → logs and offers the sales contact (no live handoff).

**Done when:** PDF Test Scenarios 1–3 pass as automated conversation tests.

### Step 8: Error handling
| Case | Handling |
|---|---|
| Empty / low-confidence transcript | "Sorry, I didn't catch that. Could you repeat?" (localized); after 3 consecutive failures offer sales contact |
| User silence | Nudge at ~8s, again at ~15s, then polite close |
| STT/LLM/TTS exception | Retry once; switch to fallback provider; otherwise apologize and end gracefully |
| Noisy audio | Same as low-confidence; optionally enable noise cancellation (LiveKit Cloud BVC) # VERIFY |
| Tool failure | Apologize, offer sales contact |
Wrap provider calls in try/except with structured logs; never let an exception kill the session.

### Step 9: Analytics and logging
Register on the session: `user_input_transcribed`, `metrics_collected`, `conversation_item_added`, `close` events (VERIFY names). `MetricsCollector` records: call duration, turn count, switches (count + timestamps), topic categories (from scope matcher + tool use), scope redirects, and per-turn latency (STT final → LLM first token → TTS first byte → e2e). On close, write the call summary to SQLite and JSONL, and optionally run `summarize()`.

### Step 10: Tests
- `test_language_switching.py`, `test_scope_validation.py` (pure unit tests, no network).
- `test_llm.py`, `test_stt.py` (mock providers; one optional live smoke test behind an env flag).
- `test_tools.py`.
- `pytest -q` in CI (GitHub Actions) plus `ruff check` and `mypy`.

### Step 11: Evaluation harness
- `eval/scope_eval.py`: loads `eval/cases/scope_cases.yaml` (100+), runs the validator + LLM in text mode, asserts no forbidden content.
- `eval/language_eval.py`: scripted en↔hi dialogues; checks detection and context carry-over.
- `eval/latency_eval.py`: 50+ turns, reports p50/p95 for each stage.
- `eval/report.py`: renders `docs/METRICS_REPORT.md`.
- Soak: run 5 concurrent sessions for 30 minutes, record RSS memory.

### Step 12: Docker and deploy
```dockerfile
FROM python:3.11-slim
RUN useradd -m app
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
RUN python -m src.main download-files
USER app
CMD ["python", "-m", "src.main", "start"]
```
Deploy: any container host (AWS ECS/Fargate, GCP Cloud Run needs always-on worker so prefer a VM/ECS, or Modal). The worker connects *outbound* to LiveKit Cloud, so no public inbound port is needed. Add a health log and optional Prometheus endpoint.

### Step 13: Documentation and demo
`README.md` (quickstart, env vars, run modes), `docs/ARCHITECTURE.md` (Mermaid from §2), `SETUP.md`, `DEPLOYMENT.md`, `TROUBLESHOOTING.md` (no audio, wrong language, high latency, provider errors), 5–10 slides, 3–5 min video, Q&A doc, roadmap (human handoff, third language, CRM integration, voice fingerprinting).

### Step 14: Bonus (only after everything above passes)
1. Conversation summary (+3), sentiment (+3), tone adaptation (+2).
2. Third language, Kannada (`kn-IN`) or Tamil (`ta-IN`) (+5): add to `voices.yaml`, patterns, redirects, `LanguageManager` script ranges (Kannada `\u0C80-\u0CFF`, Tamil `\u0B80-\u0BFF`), eval cases.
3. Deployment with monitoring (+4), tests (+3), video (+2).

---

## 5. Latency Checklist (apply during Steps 2, 6, 11)
- Stream everything; speak at the first sentence boundary.
- Silero `min_silence_duration` ≈ 0.4–0.6s; try the turn-detector model.
- Small, fast LLM; short prompt; `max_tokens` ≈ 150; temperature 0.2–0.4.
- Rule-based gate first; LLM classifier only for ambiguous inputs and in parallel.
- Deploy the worker near LiveKit's region and providers (India/Singapore).
- Log stage timings every turn from day one.

## 6. Milestone Map

| Week | Steps | Gate |
|---|---|---|
| 1 | 0–2 | English voice loop works, architecture doc drafted |
| 2 | 3–5 | Hindi + switching works live |
| 3 | 6–7 | Scope eval 0 leaks; presale tools work (mid-project review) |
| 4 | 8–9 | Errors handled, logs/analytics complete |
| 5 | 10–11 | Tests + metrics report; latency targets met (code review) |
| 6 | 12–14 | Docker, docs, slides, demo (final evaluation) |
