import json
import re

from backend.config import settings
from backend.engine.world import World
from backend.llm.client import LLMUnavailableError, OpenAICompatibleClient
from backend.llm.mock import mock_parse
from backend.models.schemas import GameState, ParseResult


class LLMOutputError(LLMUnavailableError):
    """Raised when the LLM returns malformed or schema-invalid output."""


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
        result = mock_parse(player_input, state, world)
        if result.needs_clarification:
            result.actions = []
        return result

    room = world.get_room(state.room) or {}
    room_items = state.room_items.get(state.room, [])
    exits = list(room.get("exits", {}).keys())
    known_items = list(world.items.keys())

    system_prompt = (
        "You are ONLY a natural-language action parser for a text adventure game.\n"
        "Your job:\n"
        "- Translate player language into structured JSON actions.\n"
        "- You do NOT validate game legality.\n"
        "- You do NOT modify game state.\n"
        "- You must NEVER invent items, rooms, characters, prices, health, coins, flags, or outcomes.\n"
        "- If the input is genuinely ambiguous (e.g., 'use it', 'take it'), set needs_clarification=true, "
        "actions=[], and provide a short clarification_question.\n"
        "- For multi-action input (e.g., 'take lantern and go north'), output sequential actions in order.\n"
        "- Supported action types ONLY: move, take, drop, use, talk, trade, look, inventory.\n"
        "- Output ONLY valid JSON matching this exact schema:\n"
        '{"actions": [{"type": "move|take|drop|use|talk|trade|look|inventory", "args": {...}}], '
        '"needs_clarification": false, "clarification_question": null}\n'
        "Action arg formats:\n"
        '- move: {"direction": "north|south|east|west|up|down"}\n'
        '- take/drop/use: {"item": "<item_id>"}\n'
        '- talk: {"target": "mara"}\n'
        '- trade: {"mode": "buy|sell", "item": "<item_id>"}\n'
        '- look/inventory: {}'
    )
    user_prompt = (
        f"Current room: {state.room} (exits: {exits}, items in room: {room_items})\n"
        f"Inventory: {state.inventory}\n"
        f"Known item IDs: {known_items}\n"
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
        result = ParseResult.model_validate(data)
    except Exception as exc:
        raise LLMOutputError(f"Failed to parse LLM JSON output: {exc}") from exc

    if result.needs_clarification:
        result.actions = []
    return result
