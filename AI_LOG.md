# AI Collaboration Log (`AI_LOG.md`)

## AI Tools Used
- Antigravity coding assistant (Gemini-based)

## Prompts & Phases
- **Phase 1 (Foundation):** Scaffolded repository structure, `world.yaml` (8 rooms, 12 items, 2 locked doors, 1 shopkeeper), `RULES.md`, FastAPI backend, deterministic rule engine, SQLite persistence, OpenAI-compatible + mock LLM layer, and 17 deterministic pytest tests.
- **Phase 2 (LLM Integration & Eval):** Hardened parser/narrator prompts and schema validation, added `eval/sample_sessions.jsonl` (6 sessions, 61 turns), `eval/walkthrough.txt` (60 turns), `eval/run_eval.py`, `tests/test_llm.py`, and expanded API tests (23 tests total).

## Mistakes Caught & Fixed
1. **Test Monkeypatch Cleanup (`tests/test_api.py`):** In `test_llm_unavailable_returns_503_without_mutating_state`, toggling `settings.mock_llm = True` after monkeypatching `backend.api.routes.parse_player_input` still triggered the mock exception until `monkeypatch.undo()` was added.
2. **Windows SQLite Connection Handle Leak (`backend/persistence/database.py`):** Using `with sqlite3.connect(...) as conn:` in Python commits/rolls back transactions but does not close the file handle, causing `PermissionError: [WinError 32]` during temporary directory cleanup in `eval/run_eval.py` on Windows. Fixed by explicitly closing `conn` in `finally` blocks.

## Approximate Development Time
- Phase 1: ~15 minutes
- Phase 2: ~15 minutes
