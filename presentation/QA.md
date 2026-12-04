# Demo Q&A preparation

**Which languages are supported?** English and Hindi, with explicit commands and conservative turn-based switching.

**How are unsafe questions handled?** A deterministic multilingual input gate redirects pricing, timelines, legal requests, competitors, prompt injection, and unrelated topics. An output guard checks streamed responses before TTS.

**What facts can the assistant state?** Only facts in `config/knowledge/presale_knowledge_sheet.yaml`.

**What happens when a provider fails?** The current baseline retries transient operations once and logs failures. Production deployment should add provider-specific fallback and alerting.

**How are secrets handled?** Put them in a local `.env`; `.env` is excluded from Git and Docker builds.
