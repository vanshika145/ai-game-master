import re

from backend.engine.world import World
from backend.models.schemas import ExecutedAction, GameState, ParseResult, ParsedAction

AMBIGUOUS_PRONOUNS = {"it", "that", "this", "them", "something", "one"}


def _split_clauses(text: str) -> list[str]:
    parts = re.split(r"\s*(?:,?\s+\band\b\s+|,?\s+\bthen\b\s+|;|,)\s*", text.strip(), flags=re.IGNORECASE)
    return [p.strip() for p in parts if p.strip()]


def _extract_item(clause: str, prefixes: tuple[str, ...]) -> str:
    lowered = clause.lower().strip()
    for prefix in prefixes:
        if lowered.startswith(prefix):
            rest = lowered[len(prefix) :].strip()
            rest = re.sub(r"^(the|a|an)\s+", "", rest).strip()
            return rest
    return ""


def mock_parse(player_input: str, state: GameState, world: World) -> ParseResult:
    """Deterministic mock parser for MOCK_LLM=1 and offline testing."""
    text = player_input.strip()
    if not text:
        return ParseResult(
            needs_clarification=True,
            clarification_question="What would you like to do?",
        )

    clauses = _split_clauses(text)
    actions: list[ParsedAction] = []

    for clause in clauses:
        low = clause.lower().strip(" .!?")

        # Ambiguity checks
        if low in ("use", "use it", "use that", "take", "take it", "grab it", "drop", "drop it", "buy", "buy it", "sell", "sell it"):
            verb = low.split()[0]
            return ParseResult(
                actions=[],
                needs_clarification=True,
                clarification_question=f"Which item would you like to {verb}?",
            )

        # Look
        if low in ("look", "look around", "examine room", "where am i"):
            actions.append(ParsedAction(type="look", args={}))
            continue

        # Inventory
        if low in ("inventory", "inv", "i", "what am i carrying", "check inventory", "bag"):
            actions.append(ParsedAction(type="inventory", args={}))
            continue

        # Move
        move_match = re.match(r"^(?:go|move|walk|head|travel|climb)\s+(?:to\s+)?(north|south|east|west|up|down|n|s|e|w|u|d)$", low)
        if move_match:
            actions.append(ParsedAction(type="move", args={"direction": move_match.group(1)}))
            continue
        if low in ("north", "south", "east", "west", "up", "down", "n", "s", "e", "w", "u", "d"):
            actions.append(ParsedAction(type="move", args={"direction": low}))
            continue

        # Take
        if low.startswith(("take ", "grab ", "pick up ", "get ", "collect ")):
            item_raw = _extract_item(low, ("take ", "grab ", "pick up ", "get ", "collect "))
            if item_raw in AMBIGUOUS_PRONOUNS or not item_raw:
                return ParseResult(
                    needs_clarification=True,
                    clarification_question="Which item would you like to take?",
                )
            actions.append(ParsedAction(type="take", args={"item": item_raw}))
            continue

        # Drop
        if low.startswith(("drop ", "leave ", "discard ")):
            item_raw = _extract_item(low, ("drop ", "leave ", "discard "))
            if item_raw in AMBIGUOUS_PRONOUNS or not item_raw:
                return ParseResult(
                    needs_clarification=True,
                    clarification_question="Which item would you like to drop?",
                )
            actions.append(ParsedAction(type="drop", args={"item": item_raw}))
            continue

        # Use
        if low.startswith(("use ", "light ", "read ", "drink ", "eat ", "place ", "unlock with ")):
            item_raw = _extract_item(low, ("use ", "light ", "read ", "drink ", "eat ", "place ", "unlock with "))
            if item_raw in AMBIGUOUS_PRONOUNS or not item_raw:
                return ParseResult(
                    needs_clarification=True,
                    clarification_question="Which item would you like to use?",
                )
            actions.append(ParsedAction(type="use", args={"item": item_raw}))
            continue

        # Talk
        if low.startswith(("talk", "speak", "chat", "ask")):
            target_match = re.sub(r"^(?:talk|speak|chat|ask)\s*(?:to|with)?\s*", "", low).strip()
            actions.append(ParsedAction(type="talk", args={"target": target_match} if target_match else {}))
            continue

        # Trade: buy / sell
        if low.startswith(("buy ", "purchase ")):
            item_raw = _extract_item(low, ("buy ", "purchase "))
            if item_raw in AMBIGUOUS_PRONOUNS or not item_raw:
                return ParseResult(
                    needs_clarification=True,
                    clarification_question="Which item would you like to buy?",
                )
            actions.append(ParsedAction(type="trade", args={"mode": "buy", "item": item_raw}))
            continue

        if low.startswith("sell "):
            item_raw = _extract_item(low, ("sell ",))
            if item_raw in AMBIGUOUS_PRONOUNS or not item_raw:
                return ParseResult(
                    needs_clarification=True,
                    clarification_question="Which item would you like to sell?",
                )
            actions.append(ParsedAction(type="trade", args={"mode": "sell", "item": item_raw}))
            continue

        return ParseResult(
            needs_clarification=True,
            clarification_question=f"I didn't understand '{clause}'. Try actions like move, take, drop, use, talk, buy, sell, look, or inventory.",
        )

    return ParseResult(actions=actions, needs_clarification=False)


def mock_narrate(
    state: GameState,
    executed: list[ExecutedAction],
    world: World,
    needs_clarification: bool,
    clarification_question: str | None = None,
) -> str:
    """Deterministic mock narrator for MOCK_LLM=1."""
    if state.status == "won" and not executed:
        return "The game is already over — you have restored the Sunstone Amulet and won!"
    if state.status == "lost" and not executed:
        return "The game is already over — your adventure ended in the dark."

    if needs_clarification:
        return clarification_question or "Could you clarify what you want to do?"

    if not executed:
        room = world.get_room(state.room)
        return room["description"] if room else "You stand in silence."

    lines = [act.reason for act in executed]
    last = executed[-1]
    if last.valid and last.type in ("move", "look"):
        room = world.get_room(state.room)
        if room:
            lines.append(room["description"])
    if state.status == "won":
        lines.append("Victory! Dawn breaks over Virelia Manor.")
    elif state.status == "lost":
        lines.append("You have fallen. Game over.")
    return " ".join(lines)
