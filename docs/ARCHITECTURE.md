# Architecture

```mermaid
flowchart TD
  Caller --> LiveKit --> Worker
  Worker --> VAD --> STT --> LanguageManager --> ScopeGate
  ScopeGate -->|allowed| LLM --> OutputGuard --> TTS
  ScopeGate -->|blocked| Redirect --> TTS
  Worker --> SQLite
```

The worker keeps conversation state provider-independent. Provider factories are isolated in `src/*_engine.py`.

