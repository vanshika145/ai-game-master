from pathlib import Path
import pytest

from backend.engine.game_engine import execute_turn
from backend.engine.rules import apply_action
from backend.engine.world import World
from backend.models.schemas import ParseResult, ParsedAction

WORLD_PATH = Path(__file__).resolve().parent.parent / "world.yaml"


@pytest.fixture
def world() -> World:
    return World.from_yaml(WORLD_PATH)


def _all_item_count(state) -> int:
    in_rooms = sum(len(items) for items in state.room_items.values())
    in_inv = len(state.inventory)
    in_shop = sum(len(stock) for stock in state.shop_stock.values())
    consumed = len(state.consumed_items)
    return in_rooms + in_inv + in_shop + consumed


def test_world_has_8_rooms_and_12_items(world: World):
    assert len(world.rooms) == 8
    assert len(world.items) == 12
    state = world.create_initial_state()
    assert _all_item_count(state) == 12


def test_valid_and_invalid_movement(world: World):
    state = world.create_initial_state()
    assert state.room == "courtyard"

    # Valid movement: north -> foyer
    state, res = apply_action(state, ParsedAction(type="move", args={"direction": "north"}), world)
    assert res.valid is True
    assert state.room == "foyer"

    # Invalid movement: no 'up' exit in foyer
    state2, res2 = apply_action(state, ParsedAction(type="move", args={"direction": "up"}), world)
    assert res2.valid is False
    assert state2.room == "foyer"


def test_locked_door_without_and_with_key(world: World):
    state = world.create_initial_state()
    state.room = "foyer"

    # Locked door north (library) without iron_key
    state_no_key, res_fail = apply_action(state, ParsedAction(type="move", args={"direction": "north"}), world)
    assert res_fail.valid is False
    assert state_no_key.room == "foyer"
    assert state_no_key.flags["library_unlocked"] is False

    # Give iron_key and try again
    state_no_key.inventory.append("iron_key")
    state_unlocked, res_ok = apply_action(state_no_key, ParsedAction(type="move", args={"direction": "north"}), world)
    assert res_ok.valid is True
    assert state_unlocked.room == "library"
    assert state_unlocked.flags["library_unlocked"] is True


def test_take_drop_and_item_conservation(world: World):
    state = world.create_initial_state()
    assert "lantern" in state.room_items["courtyard"]

    state, res_take = apply_action(state, ParsedAction(type="take", args={"item": "lantern"}), world)
    assert res_take.valid is True
    assert "lantern" in state.inventory
    assert "lantern" not in state.room_items["courtyard"]
    assert _all_item_count(state) == 12

    state, res_drop = apply_action(state, ParsedAction(type="drop", args={"item": "lantern"}), world)
    assert res_drop.valid is True
    assert "lantern" not in state.inventory
    assert "lantern" in state.room_items["courtyard"]
    assert _all_item_count(state) == 12


def test_inventory_limit(world: World):
    state = world.create_initial_state()
    # Fill inventory to max (5)
    state.inventory = ["lantern", "old_journal", "silver_brooch", "healing_herb", "oil_flask"]
    state.room = "greenhouse"
    state.room_items["greenhouse"] = ["iron_key"]

    next_state, res = apply_action(state, ParsedAction(type="take", args={"item": "iron_key"}), world)
    assert res.valid is False
    assert "full" in res.reason.lower()
    assert len(next_state.inventory) == 5
    assert "iron_key" in next_state.room_items["greenhouse"]


def test_health_bounds_and_loss_condition(world: World):
    state = world.create_initial_state()
    # Test upper bound clamping (80 + 20 = 100, and 90 + 35 = 100)
    state.health = 90
    state.inventory.append("health_potion")
    state.shop_stock["mara"].pop("health_potion", None)
    state, res_heal = apply_action(state, ParsedAction(type="use", args={"item": "health_potion"}), world)
    assert res_heal.valid is True
    assert state.health == 100

    # Test lower bound clamping and loss condition in dark cellar
    state.room = "cellar"
    state.flags["lantern_lit"] = False
    state.health = 20  # dark_cellar_damage is 30 -> clamped to 0, status = lost
    state, res_dmg = apply_action(state, ParsedAction(type="take", args={"item": "sunstone_amulet"}), world)
    assert res_dmg.valid is False
    assert state.health == 0
    assert state.status == "lost"


def test_buy_insufficient_coins_and_sell_and_coin_bounds(world: World):
    state = world.create_initial_state()
    state.room = "market_stall"
    # Player starts with 10 coins; brass_key costs 15
    state, res_fail = apply_action(state, ParsedAction(type="trade", args={"mode": "buy", "item": "brass_key"}), world)
    assert res_fail.valid is False
    assert "insufficient coins" in res_fail.reason.lower()
    assert state.coins == 10

    # Sell silver_brooch (+15 coins -> 25 coins)
    state.room_items["garden"].remove("silver_brooch")
    state.inventory.append("silver_brooch")
    state, res_sell = apply_action(state, ParsedAction(type="trade", args={"mode": "sell", "item": "silver_brooch"}), world)
    assert res_sell.valid is True
    assert state.coins == 25
    assert "silver_brooch" not in state.inventory
    assert "silver_brooch" in state.shop_stock["mara"]
    assert _all_item_count(state) == 12

    # Now buy brass_key (15 coins -> 10 coins remaining)
    state, res_buy = apply_action(state, ParsedAction(type="trade", args={"mode": "buy", "item": "brass_key"}), world)
    assert res_buy.valid is True
    assert state.coins == 10
    assert "brass_key" in state.inventory
    assert _all_item_count(state) == 12

    # Test upper coin bound (999)
    state.coins = 995
    state.inventory.append("ancient_tome")  # sell_price 20
    state.room_items["library"].remove("ancient_tome")
    state, res_cap = apply_action(state, ParsedAction(type="trade", args={"mode": "sell", "item": "ancient_tome"}), world)
    assert res_cap.valid is True
    assert state.coins == 999


def test_win_condition(world: World):
    state = world.create_initial_state()
    state.room = "observatory"
    state.room_items["cellar"].remove("sunstone_amulet")
    state.inventory.append("sunstone_amulet")

    state, res = apply_action(state, ParsedAction(type="use", args={"item": "sunstone_amulet"}), world)
    assert res.valid is True
    assert state.flags["amulet_placed"] is True
    assert state.status == "won"
    assert _all_item_count(state) == 12


def test_multi_action_stops_after_first_invalid_action(world: World):
    state = world.create_initial_state()
    parse_result = ParseResult(
        actions=[
            ParsedAction(type="take", args={"item": "lantern"}),      # valid
            ParsedAction(type="move", args={"direction": "west"}),    # invalid (no west exit in courtyard)
            ParsedAction(type="move", args={"direction": "north"}),   # must NOT be executed
        ]
    )

    new_state, executed, needs_clarification = execute_turn(state, parse_result, world)
    assert needs_clarification is False
    assert len(executed) == 2
    assert executed[0].valid is True
    assert executed[1].valid is False
    assert "lantern" in new_state.inventory
    assert new_state.room == "courtyard"
