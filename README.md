# AI Game Master

A deterministic text-adventure game engine powered by FastAPI, SQLite, and an OpenAI-compatible local LLM interface.

> **Core Principle:** AI suggests; deterministic code decides.

## Architecture Overview

```text
Player input
  → LLM / Mock Parser (structured actions + ambiguity detection)
  → Pydantic Schema Validation
  → Deterministic Rule Engine (sole authority over state & rules)
  → SQLite Persistence
  → Grounded Narration
```

## Project Structure

- `world.yaml` — 8 rooms, 12 items, 2 locked doors, 1 shopkeeper (`mara`), starting state, and win condition.
- `RULES.md` — Formal specification of all deterministic game rules.
- `backend/` — FastAPI application, Pydantic schemas, deterministic rule engine, SQLite persistence, and OpenAI-compatible + mock LLM layer.
- `tests/` — Deterministic pytest suite (no LLM server required).
- `BRIEF.md` — Assessment brief summary and world design overview.
- `DECISIONS.md` — Key architectural and engineering decisions.

## Setup & Running (Windows / PowerShell)

1. Create a virtual environment and install dependencies:
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```
2. Copy `.env.example` to `.env` (defaults to `MOCK_LLM=1` for offline development):
   ```powershell
   Copy-Item .env.example .env
   ```
3. Run the test suite:
   ```powershell
   pytest -v
   ```
4. Start the backend server:
   ```powershell
   uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
   ```

### Makefile Equivalents (Git Bash / WSL)

- `make run` — Starts the FastAPI backend with Uvicorn.
- `make test` — Runs `pytest -v`.
- `make eval` — Evaluation harness placeholder.

## API Endpoints

- `GET /api/health` → `{"ok": true}`
- `POST /api/new` → `{"session_id": "g1"}` → initializes and persists a new game session.
- `POST /api/turn` → `{"session_id": "g1", "input": "..."}` → parses, validates, executes, persists, and narrates a turn.
