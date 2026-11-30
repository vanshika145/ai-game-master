# AI Game Master

A deterministic text-adventure game engine powered by FastAPI, SQLite, and an OpenAI-compatible local LLM interface.

> **Core Principle:** AI suggests; deterministic code decides.

## Parser / Narrator Architecture

```text
Player input
  → LLM / Mock Parser (structured ParseResult JSON + ambiguity detection)
  → Pydantic Schema Validation (restricts action types & clears actions on clarification)
  → Deterministic Rule Engine (sole authority over state, bounds, locks, inventory, win/loss)
  → SQLite Persistence (saved only after turn succeeds)
  → Grounded Narrator (narrates strictly from ExecutedAction results + GameState)
```

- **Parser (`backend/llm/parser.py`):** Translates natural-language input into `ParseResult` (`move`, `take`, `drop`, `use`, `talk`, `trade`, `look`, `inventory`). Strips `<think>...</think>` reasoning blocks and rejects malformed/unsupported JSON.
- **Narrator (`backend/llm/narrator.py`):** Receives only the deterministic `ExecutedAction` outcomes (`valid`, `reason`) and current `GameState`—never raw model intent.

## Setup & Running (Windows / PowerShell)

1. Copy `.env.example` to `.env`:
   ```powershell
   Copy-Item .env.example .env
   ```
2. **Run with `MOCK_LLM=1` (default, no Ollama required):**
   ```powershell
   python -m uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
   ```
3. **Run with local Ollama:**
   Ensure Ollama is running at `http://localhost:11434/v1` with `qwen3:4b` (or set `LLM_MODEL`), set `MOCK_LLM=0` in `.env`, and start Uvicorn:
   ```powershell
   $env:MOCK_LLM="0"
   python -m uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
   ```

## Running Tests

```powershell
python -m pytest -v
```
(In Git Bash / WSL with `make`: `make test`)

## Running Evaluation

```powershell
python -m eval.run_eval
```
(In Git Bash / WSL with `make`: `make eval`)

Results are written to `eval_results.json`.

### Current Evaluation Findings (`MOCK_LLM=1`)

- **Sample sessions (`eval/sample_sessions.jsonl`):** 6 sessions, 61 turns (including 5 custom unexpected-input cases)
  - `action_accuracy`: `1.0`
  - `state_match`: `1.0`
  - `rule_violations`: `0`
  - `unexpected_inputs_summary`: `clarification_requested: 3`, `rejected_by_rule_engine: 2`
- **44-turn walkthrough (`eval/walkthrough.txt`):** `walkthrough_won: true` (`observatory`, health `80`, coins `18`)
- **Latency (`MOCK_LLM=1`):** `p50 = 8.582 ms`, `p90 = 11.362 ms`, early 20-turn avg `6.576 ms` (`p50: 7.733 ms`) vs late 20-turn avg `6.823 ms` (`p50: 8.033 ms`).

## Frontend (React + Vite + Tailwind CSS)

The desktop-oriented UI lives in `frontend/` and communicates exclusively with the FastAPI backend via `frontend/src/api/client.js` (Vite proxies `/api` to `http://localhost:8000` in development).

1. Install frontend dependencies:
   ```powershell
   npm install --prefix frontend
   ```
2. Start the backend (with `MOCK_LLM=1` or Ollama):
   ```powershell
   python -m uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
   ```
3. Start the Vite dev server (in a second terminal):
   ```powershell
   npm run dev --prefix frontend
   ```
4. Build the production bundle:
   ```powershell
   npm run build --prefix frontend
   ```

## Current Limitations

- **Live LLM Evaluation:** `qwen3:4b` is integrated through Ollama and the OpenAI-compatible API. The final submitted evaluation was deliberately run with `MOCK_LLM=1` because live Qwen inference—tested separately on the development machine—exceeded the configured request timeout. Therefore, the submitted metrics represent deterministic mock parser/narrator + rule-engine behavior rather than live LLM inference.
