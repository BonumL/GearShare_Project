from collections.abc import Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.api.deps import get_db
from app.core.config import settings
from app.core.security import create_access_token
from app.main import app
from app.models import Base, User


@pytest.fixture(scope="session")
def engine() -> Iterator[Engine]:
    if not settings.test_database_url:
        raise RuntimeError("TEST_DATABASE_URL doit être configuré")
    test_engine = create_engine(settings.test_database_url, pool_pre_ping=True)
    Base.metadata.drop_all(test_engine)
    Base.metadata.create_all(test_engine)
    yield test_engine
    Base.metadata.drop_all(test_engine)


@pytest.fixture
def db(engine: Engine) -> Iterator[Session]:
    connection = engine.connect()
    transaction = connection.begin()
    session = sessionmaker(
        bind=connection,
        autoflush=False,
        autocommit=False,
    )()

    demo = User(
        id=1,
        email="demo@esiee.fr",
        password_hash="x",
        display_name="Démo",
    )
    bob = User(
        id=2,
        email="bob@esiee.fr",
        password_hash="x",
        display_name="Bob",
    )
    charlie = User(
        id=3,
        email="charlie@esiee.fr",
        password_hash="x",
        display_name="Charlie",
    )
    session.add_all([demo, bob, charlie])
    session.flush()

    yield session

    session.close()
    transaction.rollback()
    connection.close()


@pytest.fixture
def client(db: Session) -> Iterator[TestClient]:
    def override_get_db() -> Iterator[Session]:
        try:
            yield db
        except Exception:
            db.rollback()
            raise

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        test_client.headers.update(
            {"Authorization": f"Bearer {create_access_token(1)}"}
        )
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def anonymous_client(db: Session) -> Iterator[TestClient]:
    def override_get_db() -> Iterator[Session]:
        try:
            yield db
        except Exception:
            db.rollback()
            raise

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def item_velo(client: TestClient) -> dict[str, Any]:
    response = client.post(
        "/items",
        json={
            "titre": "Vélo de ville",
            "description": "Trois vitesses",
            "tarif_jour": 8.5,
        },
    )
    assert response.status_code == 201
    return response.json()


@pytest.fixture
def reservation_active(
    client: TestClient,
    item_velo: dict[str, Any],
) -> dict[str, Any]:
    response = client.post(
        "/reservations",
        json={
            "item_id": item_velo["id"],
            "date_debut": "2026-09-01",
            "date_fin": "2026-09-05",
        },
        headers={"Authorization": f"Bearer {create_access_token(2)}"},
    )
    assert response.status_code == 201
    return response.json()
