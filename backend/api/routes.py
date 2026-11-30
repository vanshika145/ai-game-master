from fastapi import APIRouter, HTTPException, Request

from backend.api.schemas import (
    HealthResponse,
    NewGameRequest,
    NewGameResponse,
    TurnRequest,
    TurnResponse,
)
from backend.engine.game_engine import execute_turn
from backend.engine.world import World
from backend.llm.client import LLMUnavailableError
from backend.llm.narrator import narrate_turn
from backend.llm.parser import parse_player_input
from backend.persistence.database import Database

router = APIRouter(prefix="/api")


def _get_world(request: Request) -> World:
    return request.app.state.world


def _get_db(request: Request) -> Database:
    return request.app.state.db


@router.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    return HealthResponse(ok=True)


@router.post("/new", response_model=NewGameResponse)
def new_game(payload: NewGameRequest, request: Request) -> NewGameResponse:
    world = _get_world(request)
    db = _get_db(request)

    state = world.create_initial_state()
    db.save_session(payload.session_id, state)
    room = world.get_room(state.room) or {}
    narration = room.get("description", "Your adventure begins.")

    return NewGameResponse(
        session_id=payload.session_id,
        state=state,
        narration=narration,
    )


@router.post("/turn", response_model=TurnResponse)
def take_turn(payload: TurnRequest, request: Request) -> TurnResponse:
    world = _get_world(request)
    db = _get_db(request)

    state = db.load_session(payload.session_id)
    if state is None:
        raise HTTPException(status_code=404, detail=f"Unknown session '{payload.session_id}'.")

    if state.status in ("won", "lost"):
        narration = narrate_turn(state, [], world, needs_clarification=False)
        return TurnResponse(
            narration=narration,
            actions=[],
            needs_clarification=False,
            state=state,
        )

    try:
        parse_result = parse_player_input(payload.input, state, world)
    except LLMUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    new_state, executed, needs_clarification = execute_turn(state, parse_result, world)

    try:
        narration = narrate_turn(
            new_state,
            executed,
            world,
            needs_clarification=needs_clarification,
            clarification_question=parse_result.clarification_question,
        )
    except LLMUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    # Persist only after both parsing and narration succeed without 503
    if not needs_clarification and new_state != state:
        db.save_session(payload.session_id, new_state)

    return TurnResponse(
        narration=narration,
        actions=executed,
        needs_clarification=needs_clarification,
        state=new_state,
    )
