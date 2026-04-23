# Changelog

## [3.0.0] - 2026-04-23

### Changed
- Replaced the realtime streaming architecture with a browser-driven interview flow.
- Removed LiveKit, Deepgram, Cartesia, and OpenAI usage from the application runtime.
- Introduced a new `ai/` module for LangGraph interview orchestration.
- Switched LLM-backed interview logic to Gemini.
- Rebuilt the frontend around browser camera, speech synthesis, and speech recognition APIs.

### Added
- `ai/state.py`
- `ai/prompts.py`
- `ai/agents.py`
- `ai/graph.py`
- `POST /start-interview`
- `POST /submit-answer`
- `POST /end-interview`

### Removed
- LiveKit agent workers
- WebRTC room connection flow
- External STT/TTS service dependencies
- OpenAI-based question generation flow
