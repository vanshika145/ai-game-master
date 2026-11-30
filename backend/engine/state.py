from backend.engine.world import World
from backend.models.schemas import GameState


def clamp_health(value: int, world: World) -> int:
    min_h = int(world.rules.get("min_health", 0))
    max_h = int(world.rules.get("max_health", 100))
    return max(min_h, min(max_h, value))


def clamp_coins(value: int, world: World) -> int:
    min_c = int(world.rules.get("min_coins", 0))
    max_c = int(world.rules.get("max_coins", 999))
    return max(min_c, min(max_c, value))


def update_terminal_status(state: GameState, world: World) -> GameState:
    """Enforce deterministic win/loss transitions."""
    if state.health <= int(world.rules.get("min_health", 0)):
        state.health = int(world.rules.get("min_health", 0))
        state.status = "lost"
        return state

    win_flag = world.rules.get("win_flag", "amulet_placed")
    if state.flags.get(win_flag, False):
        state.status = "won"
    return state
