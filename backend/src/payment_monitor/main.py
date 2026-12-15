from pathlib import Path

from fastapi import APIRouter, FastAPI

from payment_monitor.countries import DEFAULT_PATH, load_countries

router = APIRouter()


@router.get("/")
async def root() -> dict[str, str]:
    return {"message": "Hello World"}


@router.get("/health")
async def health_check() -> dict[str, str]:
    return {"status": "ok"}


def create_app(countries_path: Path = DEFAULT_PATH) -> FastAPI:
    """Build the app. Tests call this with their own config file.

    The config is loaded here, before the app exists, so a broken
    countries.yaml stops `fastapi dev` with the validation error (fail fast).
    """
    countries = load_countries(countries_path)

    app = FastAPI(title="Payment Monitor")
    app.state.countries = countries
    app.include_router(router)
    return app


app = create_app()
