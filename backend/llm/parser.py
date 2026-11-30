import json
import re

from backend.config import settings
from backend.engine.world import World
from backend.llm.client import LLMUnavailableError, OpenAICompatibleClient
from backend.llm.mock import mock_parse
from backend.models.schemas import GameState, ParseResult


def _extract_json(text: str) -> str:
    fenced = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, flags=re.DOTALL)
    if fenced:
        return fenced.group(1)
    brace_match = re.search(r"\{.*\}", text, flags=re.DOTALL)
    if brace_match:
        return brace_match.group(0)
    return text


def parse_player_input(player_input: str, state: GameState, world: World) -> ParseResult:
    """Parse natural-language player input into structured actions."""
    if settings.mock_llm:
        return mock_parse(player_input, state, world)

    room = world.get_room(state.room) or {}
    room_items = state.room_items.get(state.room, [])
    exits = list(room.get("exits", {}).keys())

    system_prompt = (
        "You are an action parser for a text adventure game. "
        "Convert the player's input into JSON matching this schema:\n"
        '{"actions": [{"type": "move|take|drop|use|talk|trade|look|inventory", "args": {...}}], '
        '"needs_clarification": false, "clarification_question": null}\n'
        "Rules:\n"
        "- move: args={\"direction\": \"north|south|east|west|up|down\"}\n"
        "- take/drop/use: args={\"item\": \"<item_id>\"}\n"
        "- talk: args={\"target\": \"mara\"}\n"
        "- trade: args={\"mode\": \"buy|sell\", \"item\": \"<item_id>\"}\n"
        "- look/inventory: args={}\n"
        "- If ambiguous (e.g. 'use it'), set needs_clarification=true, actions=[], and set clarification_question.\n"
        "- Return ONLY valid JSON."
    )
    user_prompt = (
        f"Current room: {state.room} (exits: {exits}, items here: {room_items})\n"
        f"Inventory: {state.inventory}\n"
        f"Player input: {player_input}"
    )

    client = OpenAICompatibleClient()
    raw = client.chat(
        [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        temperature=0.0,
    )
    try:
        data = json.loads(_extract_json(raw))
        return ParseResult.model_validate(data)
    except Exception as exc:
        raise LLMUnavailableError(f"Failed to parse LLM JSON output: {exc}") from exc
