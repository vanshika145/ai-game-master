from typing import Any, Literal
from pydantic import BaseModel, Field

GameStatus = Literal["playing", "won", "lost"]
ActionType = Literal["move", "take", "drop", "use", "talk", "trade", "look", "inventory"]


class GameState(BaseModel):
    """Complete deterministic state of a game session."""

    room: str
    inventory: list[str] = Field(default_factory=list)
    health: int = 80
    coins: int = 10
    flags: dict[str, bool] = Field(default_factory=dict)
    status: GameStatus = "playing"
    room_items: dict[str, list[str]] = Field(default_factory=dict)
    shop_stock: dict[str, dict[str, int]] = Field(default_factory=dict)
    consumed_items: list[str] = Field(default_factory=list)


class ParsedAction(BaseModel):
    """A single structured action suggested by the parser."""

    type: ActionType
    args: dict[str, Any] = Field(default_factory=dict)


class ParseResult(BaseModel):
    """Structured output from the natural-language command parser."""

    actions: list[ParsedAction] = Field(default_factory=list)
    needs_clarification: bool = False
    clarification_question: str | None = None


class ExecutedAction(BaseModel):
    """Result of executing a single action through the deterministic rule engine."""

    type: ActionType
    args: dict[str, Any] = Field(default_factory=dict)
    valid: bool
    reason: str
