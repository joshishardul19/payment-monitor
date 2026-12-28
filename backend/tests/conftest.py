"""Fixtures shared by every test file. pytest finds this file automatically."""

from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine
from sqlalchemy.orm import Session

from payment_monitor.api import get_session
from payment_monitor.countries import load_countries
from payment_monitor.db import make_engine
from payment_monitor.main import create_app
from payment_monitor.models import Base
from payment_monitor.seed import seed_database


@pytest.fixture
def engine(tmp_path: Path) -> Iterator[Engine]:
    """A fresh, empty database for each test. Never the real one."""
    db_engine = make_engine(f"sqlite:///{tmp_path / 'test.db'}")
    Base.metadata.create_all(db_engine)
    yield db_engine
    db_engine.dispose()


@pytest.fixture
def session(engine: Engine) -> Iterator[Session]:
    with Session(engine) as db_session:
        yield db_session


@pytest.fixture
def client(engine: Engine) -> Iterator[TestClient]:
    """The real app, but every request uses the test's temporary database."""
    with Session(engine) as session:
        seed_database(session, load_countries(), seed=42)
        session.commit()

    def session_on_test_db() -> Iterator[Session]:
        with Session(engine) as session:
            yield session

    app = create_app()
    app.dependency_overrides[get_session] = session_on_test_db  # the one-line swap
    with TestClient(app) as test_client:
        yield test_client
