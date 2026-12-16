from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import jwt
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import EmailDejaUtilise
from app.core.security import create_access_token, verify_password
from app.main import STATUS_PAR_EXCEPTION, app
from app.models import User
from app.repositories.user import UserRepository
from app.routers.auth import get_auth_service
from app.services.auth import AuthService


class FakeAuthService:
    def register(
        self,
        *,
        email: str,
        password: str,
        display_name: str,
    ) -> SimpleNamespace:
        if email == "taken@example.com":
            raise EmailDejaUtilise("Cette adresse email est déjà utilisée")
        return SimpleNamespace(
            id=1,
            email=email,
            display_name=display_name,
            created_at=datetime(2026, 1, 1, tzinfo=timezone.utc),
            password_hash="must-not-be-returned",
        )


class FakeUserRepository:
    def __init__(self, existing_user: object | None = None) -> None:
        self.existing_user = existing_user
        self.added_user: dict[str, str] | None = None

    def get_by_email(self, email: str) -> object | None:
        return self.existing_user

    def add(
        self,
        *,
        email: str,
        password_hash: str,
        display_name: str,
    ) -> SimpleNamespace:
        self.added_user = {
            "email": email,
            "password_hash": password_hash,
            "display_name": display_name,
        }
        return SimpleNamespace(id=1, **self.added_user)


def test_inscription_retourne_201_sans_exposer_le_hash() -> None:
    app.dependency_overrides[get_auth_service] = lambda: FakeAuthService()
    try:
        with TestClient(app) as client:
            response = client.post(
                "/auth/register",
                json={
                    "email": "new@example.com",
                    "password": "un-mot-de-passe-solide",
                    "display_name": "Nouvel utilisateur",
                },
            )
    finally:
        app.dependency_overrides.pop(get_auth_service, None)

    assert response.status_code == 201
    result = response.json()
    assert result["id"] == 1
    assert result["email"] == "new@example.com"
    assert result["display_name"] == "Nouvel utilisateur"
    assert "password_hash" not in result


def test_inscription_persiste_le_hash_et_permet_la_connexion(
    db: Session,
    anonymous_client: TestClient,
) -> None:
    db.execute(
        text(
            "SELECT setval(pg_get_serial_sequence('users', 'id'), "
            "(SELECT MAX(id) FROM users))"
        )
    )
    email = "login-integration@example.com"
    password = "mot-de-passe-de-test"

    register_response = anonymous_client.post(
        "/auth/register",
        json={
            "email": email,
            "password": password,
            "display_name": "Compte de test",
        },
    )
    assert register_response.status_code == 201

    user = UserRepository(db).get_by_email(email)
    assert user is not None
    assert user.password_hash != password
    assert verify_password(password, user.password_hash)

    login_response = anonymous_client.post(
        "/auth/login",
        data={"username": email, "password": password},
    )
    assert login_response.status_code == 200
    assert login_response.json()["token_type"] == "bearer"

    me_response = anonymous_client.get(
        "/auth/me",
        headers={
            "Authorization": f"Bearer {login_response.json()['access_token']}"
        },
    )
    assert me_response.status_code == 200
    assert me_response.json()["email"] == email

    failed_login = anonymous_client.post(
        "/auth/login",
        data={"username": email, "password": "wrong-password"},
    )
    assert failed_login.status_code == 401
    assert failed_login.headers["WWW-Authenticate"] == "Bearer"


def test_service_hache_le_mot_de_passe_avant_ajout(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repository = FakeUserRepository()
    monkeypatch.setattr(
        "app.services.auth.hash_password",
        lambda password: f"hash:{password}",
    )

    AuthService(repository).register(
        email="new@example.com",
        password="un-mot-de-passe-solide",
        display_name="Nouvel utilisateur",
    )

    assert repository.added_user is not None
    assert repository.added_user["password_hash"] == (
        "hash:un-mot-de-passe-solide"
    )


def test_service_refuse_un_email_deja_utilise() -> None:
    repository = FakeUserRepository(existing_user=object())

    with pytest.raises(EmailDejaUtilise):
        AuthService(repository).register(
            email="taken@example.com",
            password="un-mot-de-passe-solide",
            display_name="Nouvel utilisateur",
        )

    assert repository.added_user is None


def test_email_deja_utilise_est_converti_en_409() -> None:
    app.dependency_overrides[get_auth_service] = lambda: FakeAuthService()
    try:
        with TestClient(app) as client:
            response = client.post(
                "/auth/register",
                json={
                    "email": "taken@example.com",
                    "password": "un-mot-de-passe-solide",
                    "display_name": "Nouvel utilisateur",
                },
            )
    finally:
        app.dependency_overrides.pop(get_auth_service, None)

    assert STATUS_PAR_EXCEPTION[EmailDejaUtilise] == 409
    assert response.status_code == 409


def test_get_me_retourne_l_utilisateur_connecte_sans_hash(
    client: TestClient,
) -> None:
    response = client.get("/auth/me")

    assert response.status_code == 200
    assert response.json()["id"] == 1
    assert response.json()["email"] == "demo@esiee.fr"
    assert "password_hash" not in response.json()


def test_get_me_renvoie_le_meme_401_pour_les_jetons_invalides(
    anonymous_client: TestClient,
) -> None:
    now = datetime.now(timezone.utc)
    expired_token = jwt.encode(
        {
            "sub": "1",
            "iat": now - timedelta(minutes=2),
            "exp": now - timedelta(minutes=1),
        },
        settings.jwt_secret,
        algorithm="HS256",
    )
    invalid_requests = [
        {},
        {"Authorization": "Bearer invalid"},
        {"Authorization": f"Bearer {expired_token}"},
        {"Authorization": f"Bearer {create_access_token(999999)}"},
    ]

    responses = [
        anonymous_client.get("/auth/me", headers=headers)
        for headers in invalid_requests
    ]

    assert all(response.status_code == 401 for response in responses)
    assert all(
        response.headers["WWW-Authenticate"] == "Bearer"
        for response in responses
    )
    assert len({response.json()["detail"] for response in responses}) == 1


def test_get_me_refuse_le_jeton_apres_suppression_du_compte(
    db: Session,
    anonymous_client: TestClient,
) -> None:
    user = db.get(User, 3)
    assert user is not None
    db.delete(user)
    db.flush()

    response = anonymous_client.get(
        "/auth/me",
        headers={"Authorization": f"Bearer {create_access_token(3)}"},
    )

    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"
