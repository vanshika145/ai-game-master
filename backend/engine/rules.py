from backend.engine.state import clamp_coins, clamp_health, update_terminal_status
from backend.engine.world import World
from backend.models.schemas import ExecutedAction, GameState, ParsedAction

DIRECTION_ALIASES = {
    "n": "north",
    "s": "south",
    "e": "east",
    "w": "west",
    "u": "up",
    "d": "down",
}


def _reject(state: GameState, action: ParsedAction, reason: str) -> tuple[GameState, ExecutedAction]:
    return state, ExecutedAction(
        type=action.type,
        args=dict(action.args),
        valid=False,
        reason=reason,
    )


def _accept(state: GameState, action: ParsedAction, reason: str, world: World) -> tuple[GameState, ExecutedAction]:
    update_terminal_status(state, world)
    return state, ExecutedAction(
        type=action.type,
        args=dict(action.args),
        valid=True,
        reason=reason,
    )


def apply_action(state: GameState, action: ParsedAction, world: World) -> tuple[GameState, ExecutedAction]:
    """Deterministically validate and apply a single action on a copy of GameState."""
    next_state = state.model_copy(deep=True)

    if action.type == "move":
        return _apply_move(next_state, action, world)
    if action.type == "take":
        return _apply_take(next_state, action, world)
    if action.type == "drop":
        return _apply_drop(next_state, action, world)
    if action.type == "use":
        return _apply_use(next_state, action, world)
    if action.type == "talk":
        return _apply_talk(next_state, action, world)
    if action.type == "trade":
        return _apply_trade(next_state, action, world)
    if action.type == "look":
        room = world.get_room(next_state.room)
        room_name = room["name"] if room else next_state.room
        return _accept(next_state, action, f"Observed {room_name}.", world)
    if action.type == "inventory":
        return _accept(next_state, action, "Checked inventory.", world)

    return _reject(state, action, f"Unknown action type: {action.type}")


def _apply_move(state: GameState, action: ParsedAction, world: World) -> tuple[GameState, ExecutedAction]:
    raw_dir = str(action.args.get("direction", "")).strip().lower()
    direction = DIRECTION_ALIASES.get(raw_dir, raw_dir)
    if not direction:
        return _reject(state, action, "No direction specified.")

    room = world.get_room(state.room)
    if not room:
        return _reject(state, action, f"Current room '{state.room}' does not exist.")

    exits = room.get("exits", {})
    if direction not in exits:
        return _reject(state, action, f"There is no exit to the {direction} from {room['name']}.")

    exit_cfg = exits[direction]
    unlock_flag = exit_cfg.get("unlock_flag")
    is_locked = bool(exit_cfg.get("locked", False)) and not (unlock_flag and state.flags.get(unlock_flag, False))

    if is_locked:
        req_key = exit_cfg.get("required_key")
        if req_key and req_key in state.inventory:
            if unlock_flag:
                state.flags[unlock_flag] = True
            target = exit_cfg["target"]
            state.room = target
            target_name = world.rooms[target]["name"]
            key_name = world.items[req_key]["name"]
            return _accept(state, action, f"Unlocked the door with {key_name} and moved {direction} to {target_name}.", world)
        key_label = world.items[req_key]["name"] if req_key and req_key in world.items else "a key"
        return _reject(state, action, f"The way {direction} is locked. You need {key_label}.")

    target = exit_cfg["target"]
    state.room = target
    target_name = world.rooms[target]["name"]
    return _accept(state, action, f"Moved {direction} to {target_name}.", world)


def _apply_take(state: GameState, action: ParsedAction, world: World) -> tuple[GameState, ExecutedAction]:
    raw_item = str(action.args.get("item", "")).strip()
    item_id = world.resolve_item_id(raw_item)
    if not item_id:
        return _reject(state, action, f"Unknown item '{raw_item}'.")

    room_items = state.room_items.get(state.room, [])
    if item_id not in room_items:
        item_name = world.items[item_id]["name"]
        return _reject(state, action, f"{item_name} is not in this room.")

    max_inv = int(world.rules.get("max_inventory", 5))
    if len(state.inventory) >= max_inv:
        return _reject(state, action, f"Your inventory is full (max {max_inv} items).")

    item_cfg = world.items[item_id]
    room_cfg = world.get_room(state.room) or {}
    if room_cfg.get("dark") and item_cfg.get("requires_light_to_take") and not state.flags.get("lantern_lit", False):
        dmg = int(world.rules.get("dark_cellar_damage", 30))
        state.health = clamp_health(state.health - dmg, world)
        update_terminal_status(state, world)
        return state, ExecutedAction(
            type=action.type,
            args=dict(action.args),
            valid=False,
            reason=f"It is pitch dark! You stumble into a sulfur pit and take {dmg} damage.",
        )

    room_items.remove(item_id)
    state.inventory.append(item_id)
    return _accept(state, action, f"Took {item_cfg['name']}.", world)


def _apply_drop(state: GameState, action: ParsedAction, world: World) -> tuple[GameState, ExecutedAction]:
    raw_item = str(action.args.get("item", "")).strip()
    item_id = world.resolve_item_id(raw_item)
    if not item_id:
        return _reject(state, action, f"Unknown item '{raw_item}'.")

    if item_id not in state.inventory:
        item_name = world.items[item_id]["name"]
        return _reject(state, action, f"You are not carrying {item_name}.")

    state.inventory.remove(item_id)
    state.room_items.setdefault(state.room, []).append(item_id)
    item_name = world.items[item_id]["name"]
    return _accept(state, action, f"Dropped {item_name}.", world)


def _apply_use(state: GameState, action: ParsedAction, world: World) -> tuple[GameState, ExecutedAction]:
    raw_item = str(action.args.get("item", "")).strip()
    item_id = world.resolve_item_id(raw_item)
    if not item_id:
        return _reject(state, action, f"Unknown item '{raw_item}'.")

    if item_id not in state.inventory:
        item_name = world.items[item_id]["name"]
        return _reject(state, action, f"You do not have {item_name} in your inventory.")

    item_cfg = world.items[item_id]
    if not item_cfg.get("usable", False):
        return _reject(state, action, f"{item_cfg['name']} cannot be used directly.")

    if item_id == "lantern":
        state.flags["lantern_lit"] = True
        return _accept(state, action, "You strike the flint and light the Brass Lantern.", world)

    if item_cfg.get("heal_amount"):
        heal = int(item_cfg["heal_amount"])
        old_health = state.health
        state.health = clamp_health(state.health + heal, world)
        gained = state.health - old_health
        if item_cfg.get("consumable", False):
            state.inventory.remove(item_id)
            state.consumed_items.append(item_id)
        return _accept(state, action, f"Used {item_cfg['name']} and restored {gained} health.", world)

    if item_cfg.get("is_key"):
        room = world.get_room(state.room) or {}
        target_room = item_cfg.get("unlocks_room")
        for exit_cfg in room.get("exits", {}).values():
            if exit_cfg.get("target") == target_room and exit_cfg.get("required_key") == item_id:
                unlock_flag = exit_cfg.get("unlock_flag")
                if unlock_flag:
                    state.flags[unlock_flag] = True
                return _accept(state, action, f"Unlocked the door to {world.rooms[target_room]['name']}.", world)
        return _reject(state, action, f"There is no matching locked door for {item_cfg['name']} here.")

    if item_id == "sunstone_amulet":
        if state.room == "observatory":
            state.flags["amulet_placed"] = True
            state.inventory.remove(item_id)
            state.consumed_items.append(item_id)
            return _accept(state, action, "You place the Sunstone Amulet upon the Altar of Dawn. Sunlight floods the observatory!", world)
        return _reject(state, action, "The Sunstone Amulet pulses warmly, but there is no altar here.")

    return _accept(state, action, f"Used {item_cfg['name']}: {item_cfg['description']}", world)


def _apply_talk(state: GameState, action: ParsedAction, world: World) -> tuple[GameState, ExecutedAction]:
    keeper = world.get_shopkeeper_in_room(state.room)
    if not keeper:
        return _reject(state, action, "There is no one here to talk to.")

    keeper_id, keeper_cfg = keeper
    target = str(action.args.get("target", "")).strip().lower()
    if target and target not in (keeper_id, keeper_cfg["name"].lower(), "mara", "shopkeeper", "merchant"):
        return _reject(state, action, f"{action.args.get('target')} is not here.")

    state.flags[f"talked_to_{keeper_id}"] = True
    return _accept(state, action, f"Spoke with {keeper_cfg['name']}.", world)


def _apply_trade(state: GameState, action: ParsedAction, world: World) -> tuple[GameState, ExecutedAction]:
    keeper = world.get_shopkeeper_in_room(state.room)
    if not keeper:
        return _reject(state, action, "There is no shopkeeper here to trade with.")

    keeper_id, keeper_cfg = keeper
    mode = str(action.args.get("mode", "")).strip().lower()
    raw_item = str(action.args.get("item", "")).strip()
    item_id = world.resolve_item_id(raw_item)

    if mode not in ("buy", "sell"):
        return _reject(state, action, "Trade mode must be 'buy' or 'sell'.")
    if not item_id:
        return _reject(state, action, f"Unknown item '{raw_item}'.")

    item_cfg = world.items[item_id]
    stock = state.shop_stock.setdefault(keeper_id, {})

    if mode == "buy":
        if item_id not in stock:
            return _reject(state, action, f"{keeper_cfg['name']} does not have {item_cfg['name']} for sale.")
        max_inv = int(world.rules.get("max_inventory", 5))
        if len(state.inventory) >= max_inv:
            return _reject(state, action, f"Your inventory is full (max {max_inv} items).")
        price = int(stock[item_id])
        if state.coins < price:
            return _reject(state, action, f"Insufficient coins: {item_cfg['name']} costs {price} coins, you have {state.coins}.")
        state.coins = clamp_coins(state.coins - price, world)
        del stock[item_id]
        state.inventory.append(item_id)
        return _accept(state, action, f"Bought {item_cfg['name']} for {price} coins.", world)

    # mode == "sell"
    if item_id not in state.inventory:
        return _reject(state, action, f"You do not have {item_cfg['name']} to sell.")
    sell_price = int(item_cfg.get("sell_price", 0))
    if sell_price <= 0:
        return _reject(state, action, f"{keeper_cfg['name']} is not interested in buying {item_cfg['name']}.")

    state.inventory.remove(item_id)
    stock[item_id] = max(sell_price + 2, int(item_cfg.get("buy_price", sell_price + 2)))
    state.coins = clamp_coins(state.coins + sell_price, world)
    return _accept(state, action, f"Sold {item_cfg['name']} for {sell_price} coins.", world)
