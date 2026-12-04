# API reference

Core public interfaces:

- `config.settings.get_settings()` and `load_scenario(name)` load typed environment and scenario configuration.
- `src.language_detector.LanguageManager.observe(text, stt_lang)` returns a language decision.
- `src.scope_validator.ScopeValidator.check_input(text, language)` applies the input gate.
- `src.scope_validator.ScopeValidator.check_output(text, language)` applies the output guard.
- `src.conversation_manager.ConversationManager` owns turns, entities, switches, and summaries.
- `src.tools` contains lead, meeting, resource, and escalation actions.
- `src.storage` persists calls, leads, and meetings in SQLite.

Provider-facing functions are isolated in `stt_engine.py`, `llm_processor.py`, and `tts_engine.py`.
