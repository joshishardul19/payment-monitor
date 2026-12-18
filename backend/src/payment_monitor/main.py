from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import APIRouter, FastAPI

from payment_monitor import api
from payment_monitor.countries import DEFAULT_PATH, load_countries
from payment_monitor.db import make_engine
from payment_monitor.settings import get_settings

router = APIRouter()


@router.get("/")
async def root() -> dict[str, str]:
    return {"message": "Hello World"}


@router.get("/health")
async def health_check() -> dict[str, str]:
    return {"status": "ok"}


def create_app(
    countries_path: Path = DEFAULT_PATH, database_url: str | None = None
) -> FastAPI:
    """Build the app. Tests call this with their own config file.

    The config is loaded here, before the app exists, so a broken
    countries.yaml stops `fastapi dev` with the validation error (fail fast).
    """
    countries = load_countries(countries_path)
    # Creating an engine doesn't connect yet; the first request does.
    engine = make_engine(database_url or get_settings().database_url)

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncGenerator[None]:
        yield  # the app runs here
        engine.dispose()  # on shutdown: close all database connections

    app = FastAPI(title="Payment Monitor", lifespan=lifespan)
    app.state.countries = countries
    app.state.engine = engine
    app.include_router(router)
    app.include_router(api.router)
    return app


app = create_app()
