from pathlib import Path
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from backend.api.routes import router
from backend.config import settings
from backend.engine.world import World
from backend.persistence.database import Database


def create_app(
    world_path: str | Path | None = None,
    db_path: str | Path | None = None,
) -> FastAPI:
    app = FastAPI(title="AI Game Master", version="0.1.0")

    resolved_world = world_path or settings.resolved_world_path
    resolved_db = db_path or settings.database_path

    app.state.world = World.from_yaml(resolved_world)
    app.state.db = Database(resolved_db)

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        return JSONResponse(status_code=400, content={"detail": exc.errors()})

    app.include_router(router)
    return app


app = create_app()
