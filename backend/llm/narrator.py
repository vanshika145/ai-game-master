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
        "Base your narration STRICTLY on the deterministic executed action results and current state.\n"
        "Never claim:\n"
        "- an item was taken/dropped/used when valid=false\n"
        "- a door opened or the player moved when valid=false\n"
        "- a purchase or sale happened when valid=false\n"
        "- health or coins changed unless confirmed by the action result\n"
        "Keep narration concise (2-4 sentences) and game-like."
    )
    user_prompt = (
        f"Room: {room.get('name', state.room)} - {room.get('description', '')}\n"
        f"Status: {state.status}, Health: {state.health}, Coins: {state.coins}, Inventory: {state.inventory}\n"
        f"Executed actions: {actions_summary}"
    )

    client = OpenAICompatibleClient()
    return client.chat(
        [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        temperature=0.4,
    )
