from pydantic import BaseModel, Field
from backend.models.schemas import ExecutedAction, GameState


class HealthResponse(BaseModel):
    ok: bool = True


class NewGameRequest(BaseModel):
    session_id: str = Field(..., min_length=1, max_length=128)


class NewGameResponse(BaseModel):
    session_id: str
    state: GameState
    narration: str


class TurnRequest(BaseModel):
    session_id: str = Field(..., min_length=1, max_length=128)
    input: str = Field(..., min_length=1, max_length=2000)


class TurnResponse(BaseModel):
    narration: str
    actions: list[ExecutedAction] = Field(default_factory=list)
    needs_clarification: bool = False
    state: GameState
