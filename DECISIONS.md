# Architectural Decisions (`DECISIONS.md`)

## 1. Deterministic Rule Engine Isolation ("AI Suggests; Deterministic Code Decides")
- All state transitions live in `backend/engine/rules.py` and `backend/engine/game_engine.py`.
- `apply_action` operates on a deep copy of `GameState` so a rejected action never leaks partial mutations.
- The LLM layer (`backend/llm/`) only produces `ParseResult` suggestions and post-execution narration.

## 2. Parser Prompt Design (`backend/llm/parser.py`)
- The parser prompt is strictly scoped to natural-language translation: it explicitly forbids validating legality, mutating state, or inventing items, rooms, characters, prices, health, coins, flags, or outcomes.
- It provides only the current room's exits/items, player inventory, and canonical `world.yaml` item IDs to ground entity resolution.
- Parsing and narration are intentionally separated into two distinct calls rather than one giant combined prompt, ensuring the narrator cannot see raw intent without deterministic execution results.

## 3. Structured Output Validation
- All parser outputs are parsed as JSON and validated against `ParseResult` (`backend/models/schemas.py`), which restricts `action.type` to `Literal["move", "take", "drop", "use", "talk", "trade", "look", "inventory"]`.
- If `needs_clarification=true`, `actions` is forced to `[]` so no state-changing actions can piggyback on an ambiguous turn.
- Malformed JSON or unsupported action types raise `LLMOutputError` (subclass of `LLMUnavailableError`), returning HTTP `503` without mutating state.

## 4. Qwen Thinking-Token Handling (`<think>...</think>`)
- Reasoning models such as `qwen3:4b` emit `<think>...</think>` blocks before their final answer.
- `strip_thinking_tags()` in `backend/llm/client.py` strips `<think>.*?</think>` (`re.DOTALL | re.IGNORECASE`) immediately after receiving the OpenAI-compatible response, before JSON extraction or narration.

## 5. Narrator Design (`backend/llm/narrator.py`)
- `narrate_turn()` runs **after** `execute_turn()` and receives only the deterministic `ExecutedAction` list (`type`, `args`, `valid`, `reason`) and resulting `GameState`.
- Its system prompt forbids claiming any item was taken/dropped/used, door opened, movement succeeded, trade completed, or health/coins changed when `valid=false`.

## 6. Timeout & Unavailable LLM Handling
- `OpenAICompatibleClient` uses `LLM_TIMEOUT_SECONDS` (default `30.0`s) via `httpx.Client(timeout=...)`.
- Request errors, HTTP errors, timeouts, and malformed responses raise `LLMUnavailableError`, which `POST /api/turn` maps to HTTP `503`.
- SQLite persistence (`db.save_session`) runs **only after** both parsing and narration succeed, guaranteeing zero state mutation on `503`.

## 7. API Contract & Local Persistence
- FastAPI's default `RequestValidationError` returns HTTP `422`; a custom exception handler in `backend/main.py` returns HTTP `400` for malformed requests.
- `backend/persistence/database.py` stores serialized `GameState` JSON in SQLite (`game_state.db` by default) and explicitly closes each connection in `finally` blocks.

## 8. Evaluation Methodology (`eval/run_eval.py`)
- `eval/sample_sessions.jsonl` replays 6 scripted sessions (61 turns total), including 5 custom unexpected-input cases, checking action accuracy, state match, and deterministic invariants (inventory <= 5, health in `[0, 100]`, coins in `[0, 999]`, 12-item conservation, and no state mutation on clarification).
- `eval/walkthrough.txt` replays a 60-turn end-to-end winning session to verify `walkthrough_won` and measure `p50`, `p90`, and early-vs-late turn latency.
