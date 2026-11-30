from backend.config import settings
from backend.engine.world import World
from backend.llm.client import OpenAICompatibleClient
from backend.llm.mock import mock_narrate
from backend.models.schemas import ExecutedAction, GameState


def narrate_turn(
    state: GameState,
    executed: list[ExecutedAction],
    world: World,
    needs_clarification: bool,
    clarification_question: str | None = None,
) -> str:
    """Generate natural-language narration grounded strictly in deterministic results."""
    if state.status in ("won", "lost") and not executed:
        return mock_narrate(state, executed, world, needs_clarification, clarification_question)

    if needs_clarification:
        return clarification_question or "Could you clarify which item or target you mean?"

    if settings.mock_llm:
        return mock_narrate(state, executed, world, needs_clarification, clarification_question)

    room = world.get_room(state.room) or {}
    actions_summary = [act.model_dump() for act in executed]
    system_prompt = (
        "You are the narrator for a text adventure game. "
        "Describe ONLY what happened according to the deterministic action results. "
        "Do NOT invent state changes or contradict rejected actions. Keep it concise (2-4 sentences)."
    )
    user_prompt = (
        f"Room: {room.get('name', state.room)} - {room.get('description', '')}\n"
        f"Status: {state.status}, Health: {state.health}, Coins: {state.coins}\n"
        f"Executed actions: {actions_summary}"
    )

    client = OpenAICompatibleClient()
    return client.chat(
        [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        temperature=0.5,
    )
