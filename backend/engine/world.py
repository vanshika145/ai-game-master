from pathlib import Path
from typing import Any, Optional
import yaml

from backend.models.schemas import GameState


class World:
    """Immutable representation of the game world loaded from world.yaml."""

    def __init__(self, data: dict[str, Any]) -> None:
        self.data = data
        self.title: str = data.get("title", "AI Game Master")
        self.rules: dict[str, Any] = data["rules"]
        self.rooms: dict[str, dict[str, Any]] = data["rooms"]
        self.items: dict[str, dict[str, Any]] = data["items"]
        self.shopkeepers: dict[str, dict[str, Any]] = data.get("shopkeepers", {})
        self.starting_state_cfg: dict[str, Any] = data["starting_state"]

        # Build alias lookup map: normalized string -> canonical item_id
        self._item_aliases: dict[str, str] = {}
        for item_id, item_cfg in self.items.items():
            self._item_aliases[item_id.lower()] = item_id
            self._item_aliases[item_id.replace("_", " ").lower()] = item_id
            self._item_aliases[item_cfg["name"].lower()] = item_id
            for alias in item_cfg.get("aliases", []):
                self._item_aliases[alias.lower()] = item_id

    @classmethod
    def from_yaml(cls, path: str | Path) -> "World":
        with open(path, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f)
        return cls(data)

    def create_initial_state(self) -> GameState:
        room_items: dict[str, list[str]] = {room_id: [] for room_id in self.rooms}
        shop_stock: dict[str, dict[str, int]] = {}
        for keeper_id, keeper_cfg in self.shopkeepers.items():
            shop_stock[keeper_id] = dict(keeper_cfg.get("stock", {}))

        for item_id, item_cfg in self.items.items():
            loc = item_cfg["initial_location"]
            if loc.startswith("shop:"):
                keeper_id = loc.split(":", 1)[1]
                if keeper_id not in shop_stock:
                    shop_stock[keeper_id] = {}
                if item_id not in shop_stock[keeper_id]:
                    shop_stock[keeper_id][item_id] = int(item_cfg.get("buy_price", 10))
            elif loc in room_items:
                room_items[loc].append(item_id)

        return GameState(
            room=self.starting_state_cfg["room"],
            inventory=list(self.starting_state_cfg.get("inventory", [])),
            health=int(self.starting_state_cfg.get("health", 80)),
            coins=int(self.starting_state_cfg.get("coins", 10)),
            flags=dict(self.starting_state_cfg.get("flags", {})),
            status=self.starting_state_cfg.get("status", "playing"),
            room_items=room_items,
            shop_stock=shop_stock,
            consumed_items=[],
        )

    def get_room(self, room_id: str) -> Optional[dict[str, Any]]:
        return self.rooms.get(room_id)

    def get_item(self, item_id: str) -> Optional[dict[str, Any]]:
        return self.items.get(item_id)

    def resolve_item_id(self, raw_name: str) -> Optional[str]:
        if not raw_name:
            return None
        cleaned = raw_name.strip().lower()
        return self._item_aliases.get(cleaned)

    def get_shopkeeper_in_room(self, room_id: str) -> Optional[tuple[str, dict[str, Any]]]:
        room = self.get_room(room_id)
        if not room:
            return None
        keeper_id = room.get("shopkeeper")
        if not keeper_id or keeper_id not in self.shopkeepers:
            return None
        return keeper_id, self.shopkeepers[keeper_id]
