# Architectural Decisions (`DECISIONS.md`)

## 1. Deterministic Rule Engine Isolation
- All state transitions live in `backend/engine/rules.py` and `backend/engine/game_engine.py`.
- `apply_action` operates on a deep copy of `GameState` so a rejected action never leaks partial mutations.
- The LLM layer (`backend/llm/`) only produces `ParseResult` suggestions and post-execution narration.

## 2. World & Rules as Declarative Source of Truth
- `world.yaml` defines all 8 rooms, 12 items, 2 locked exits, shopkeeper stock/prices, and numeric bounds.
- `RULES.md` documents every rule; `tests/test_engine.py` verifies them deterministically without any LLM dependency.

## 3. Handling Qwen Reasoning Output (`<think>...</think>`)
- Models such as `qwen3:4b` emit `<think>...</think>` blocks before their final answer.
- `backend/llm/client.py` strips `<think>.*?</think>` blocks (`re.DOTALL | re.IGNORECASE`) before JSON extraction in `parser.py` or narration in `narrator.py`.

## 4. API Contract & Error Semantics
- FastAPI's default `RequestValidationError` returns HTTP `422`; we register a custom exception handler in `backend/main.py` to return HTTP `400` for malformed requests as required.
- Invalid in-game actions return HTTP `200` with `valid: false` on the failed `ExecutedAction`.
- LLM connectivity/timeout/parse failures raise `LLMUnavailableError`, mapped to HTTP `503`, and state is only persisted to SQLite **after** both parsing and narration succeed.

## 5. Local Persistence with SQLite
- `backend/persistence/database.py` stores serialized `GameState` JSON per `session_id` in SQLite (`game_state.db` by default), requiring zero external database services and surviving process restarts.
