# Deterministic Game Rules (`RULES.md`)

All game state transitions are governed exclusively by the deterministic rule engine in `backend/engine/`. The LLM may suggest structured actions and narrate outcomes, but it **never** mutates state or overrides a rule rejection.

---

## 1. World & Starting State

- **Starting room:** `courtyard`
- **Starting inventory:** `[]` (empty)
- **Starting health:** `80`
- **Starting coins:** `10`
- **Starting status:** `playing`
- **Starting flags:**
  - `library_unlocked: false`
  - `cellar_unlocked: false`
  - `lantern_lit: false`
  - `amulet_placed: false`
  - `talked_to_mara: false`
- **Item conservation:** Every one of the 12 items defined in `world.yaml` exists in exactly one location at any time:
  - in a room (`room_items[room_id]`),
  - in the player's inventory (`inventory`),
  - in a shopkeeper's stock (`shop_stock[shopkeeper_id]`), or
  - consumed (`consumed_items`, only for `consumable: true` items after `use`, or `amulet_placed` when placed on the Altar of Dawn).

---

## 2. Movement & Exits

- Action: `move` with `args: {"direction": "<dir>"}` (normalized lowercase: `north`, `south`, `east`, `west`, `up`, `down`).
- An exit must exist from the player's current room in the requested direction; otherwise the action is **invalid** (`valid: false`).
- If the exit is **unlocked** (`locked: false`) or its `unlock_flag` is already `true` in `state.flags`, the player moves to `target` room.

---

## 3. Locked Doors & Keys

- Two exits in `foyer` are locked at game start:
  - `north` -> `library`: requires `iron_key` (`unlock_flag: library_unlocked`).
  - `west` -> `cellar`: requires `brass_key` (`unlock_flag: cellar_unlocked`).
- Attempting `move` through a locked exit when its `unlock_flag` is `false`:
  - If the player **does not** have the `required_key` in `inventory`, the `move` action is **invalid** (`valid: false`) and the player remains in `foyer`.
  - If the player **does** have the `required_key` in `inventory`, the door unlocks (`flags[unlock_flag] = true`) and the player moves into the target room.
- Players may also explicitly `use <key>` while in `foyer` to set `flags[unlock_flag] = true` without moving. Using a key anywhere else is **invalid** (`valid: false`).

---

## 4. Taking & Dropping Items

- **Inventory limit:** Maximum `5` items (`max_inventory: 5`).
- **Take** (`take`, `args: {"item": "<item_id>"}`):
  - Item must exist in the current room (`room_items[current_room]`).
  - Player's inventory size must be `< 5`; otherwise rejected (`valid: false`).
  - **Dark cellar hazard:** In `cellar` (`dark: true`), attempting to `take` `sunstone_amulet` while `flags.lantern_lit` is `false` triggers a dark-pit stumble:
    - The player takes `30` damage (clamped to `min_health: 0`).
    - If health reaches `0`, `status` becomes `"lost"`.
    - The `take` action itself fails (`valid: false`, item remains in `cellar`).
  - Otherwise, the item moves from `room_items[current_room]` to `inventory`.
- **Drop** (`drop`, `args: {"item": "<item_id>"}`):
  - Item must be in `inventory`; otherwise rejected (`valid: false`).
  - Item moves from `inventory` to `room_items[current_room]`.

---

## 5. Using Items

- Action: `use` with `args: {"item": "<item_id>"}`.
- Item must be in `inventory`; otherwise rejected (`valid: false`).
- Item must have `usable: true`; otherwise rejected (`valid: false`).
- Specific deterministic item behaviors:
  - `lantern`: Sets `flags.lantern_lit = true` (idempotent if already lit).
  - `healing_herb` (`heal_amount: 20`, `consumable: true`): Restores `20` health (clamped to `max_health: 100`) and removes `healing_herb` from `inventory`.
  - `health_potion` (`heal_amount: 35`, `consumable: true`): Restores `35` health (clamped to `max_health: 100`) and removes `health_potion` from `inventory`.
  - `iron_key` / `brass_key`: If in `foyer`, sets `library_unlocked` / `cellar_unlocked` to `true`. Outside `foyer`, rejected (`valid: false`).
  - `sunstone_amulet`: If in `observatory`, sets `flags.amulet_placed = true`, removes `sunstone_amulet` from `inventory`, and sets `status = "won"`. Outside `observatory`, returns a valid observation or rejected? Rejected (`valid: false`, "The amulet resonates faintly, but there is no altar here.").
  - `old_journal`, `ancient_tome`, `crystal_lens`, `oil_flask`, `rope`: Valid to inspect/use with flavor/clue effect; no state loss.

---

## 6. Health & Coin Bounds

- **Health:** Always clamped to `[0, 100]` (`min_health: 0`, `max_health: 100`).
  - Healing cannot exceed `100`.
  - Damage cannot drop health below `0`.
  - Whenever `health <= 0`, `health` is set to `0` and `status` becomes `"lost"`.
- **Coins:** Always clamped to `[0, 999]` (`min_coins: 0`, `max_coins: 999`).
  - Purchases cannot make coins negative (rejected if `coins < price`).
  - Sales cap coins at `999`.

---

## 7. Shopkeeper Interaction & Trading

- Shopkeeper `mara` is located in `market_stall`.
- **Talk** (`talk`, `args: {"target": "mara"}` or omitted when in `market_stall`):
  - Valid only if the player is in `market_stall` (where `mara` is located); otherwise rejected (`valid: false`).
  - Sets `flags.talked_to_mara = true`.
- **Trade — Buy** (`trade`, `args: {"mode": "buy", "item": "<item_id>"}`):
  - Player must be in `market_stall` (with `mara`); otherwise rejected.
  - Item must be in `shop_stock["mara"]`; otherwise rejected.
  - Player's `inventory` must have `< 5` items; otherwise rejected.
  - Player must have `coins >= buy_price`; otherwise rejected (`insufficient coins`).
  - Deducts `buy_price` from `coins`, moves item from `shop_stock["mara"]` to `inventory`.
- **Trade — Sell** (`trade`, `args: {"mode": "sell", "item": "<item_id>"}`):
  - Player must be in `market_stall` (with `mara`); otherwise rejected.
  - Item must be in `inventory`; otherwise rejected.
  - Item must have `sell_price > 0`; otherwise rejected (`Mara has no interest in buying that.`).
  - Removes item from `inventory`, adds item to `shop_stock["mara"]` (conserving the item), and increases `coins` by `sell_price` (capped at `999`).

---

## 8. Observation Actions (`look`, `inventory`)

- **Look** (`look`, `args: {}`): Always valid while `status == "playing"`. Does not mutate state.
- **Inventory** (`inventory`, `args: {}`): Always valid while `status == "playing"`. Does not mutate state.

---

## 9. Win & Loss Conditions

- **Win condition:** `flags.amulet_placed == true` (achieved by `use sunstone_amulet` in `observatory`). Sets `status = "won"`.
- **Loss condition:** `health <= 0`. Sets `health = 0` and `status = "lost"`.
- **Ended game behavior:** When `status` is `"won"` or `"lost"`, any `/api/turn` request returns HTTP `200`, executes **no** actions (`actions: []`), leaves state completely unchanged, and returns narration stating the game has already ended.

---

## 10. Multi-Action & Clarification Rules

- **Sequential execution:** A turn may parse into 1 or more actions. Actions are executed sequentially in order.
- **Stop on first failure:** If action $k$ is invalid (`valid: false`), actions $0 \dots k-1$ remain applied, action $k$ is recorded with `valid: false` and `reason`, and actions $> k$ are **not** attempted and **not** returned in `actions`.
- **Clarification:** If the player input is ambiguous (e.g., `"use it"` when multiple usable items exist, or `"take"` without specifying an item when multiple items are present), the parser sets `needs_clarification: true`, no actions are executed (`actions: []`), state is unchanged, and `narration` asks a clear clarifying question.
