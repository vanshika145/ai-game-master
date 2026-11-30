from backend.engine.rules import apply_action
from backend.engine.world import World
from backend.models.schemas import ExecutedAction, GameState, ParseResult


def execute_turn(
    state: GameState,
    parse_result: ParseResult,
    world: World,
) -> tuple[GameState, list[ExecutedAction], bool]:
    """
    Execute a parsed turn deterministically against the current GameState.

    Returns:
        (new_state, executed_actions, needs_clarification)
    """
    if state.status in ("won", "lost"):
        return state, [], False

    if parse_result.needs_clarification:
        return state, [], True

    current_state = state.model_copy(deep=True)
    executed: list[ExecutedAction] = []

    for parsed_action in parse_result.actions:
        next_state, result = apply_action(current_state, parsed_action, world)
        executed.append(result)
        current_state = next_state

        # Stop on first invalid action or terminal game state
        if not result.valid or current_state.status != "playing":
            break

    return current_state, executed, False
