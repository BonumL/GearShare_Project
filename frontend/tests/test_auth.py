from http.cookies import SimpleCookie

import pytest
from fastapi.testclient import TestClient

from app.routers.auth import chemin_local


def test_connexion_pose_cookie_http_only_avec_duree_et_redirect_local(
    client: TestClient,
    dependencies,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        dependencies[1],
        "login",
        lambda email, password: {
            "access_token": "signed-token",
            "token_type": "bearer",
            "expires_in": 3600,
        },
    )
    monkeypatch.setattr("app.routers.auth.COOKIE_SECURE", False)

    response = client.post(
        "/connexion",
        data={
            "email": "alice@example.com",
            "password": "correct-password",
            "suivant": "https://example.com",
        },
        follow_redirects=False,
    )

    assert response.status_code == 303
    assert response.headers["location"] == "/items"
    cookie = SimpleCookie()
    cookie.load(response.headers["set-cookie"])
    morsel = cookie["access_token"]
    assert morsel.value == "signed-token"
    assert morsel["httponly"]
    assert morsel["samesite"].lower() == "lax"
    assert morsel["max-age"] == "3600"
    assert not morsel["secure"]


def test_login_failure_keeps_email_but_never_renders_password(
    client: TestClient,
    dependencies,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def fail_login(email: str, password: str) -> dict:
        raise dependencies[2](401, "Email ou mot de passe incorrect")

    monkeypatch.setattr(dependencies[1], "login", fail_login)

    response = client.post(
        "/connexion",
        data={
            "email": "alice@example.com",
            "password": "never-render-this",
            "suivant": "/items/7",
        },
    )

    assert response.status_code == 401
    assert "alice@example.com" in response.text
    assert "never-render-this" not in response.text


def test_inscription_suit_post_redirect_get(
    client: TestClient,
    dependencies,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: list[tuple[str, str, str]] = []
    monkeypatch.setattr(
        dependencies[1],
        "register",
        lambda email, password, display_name: calls.append(
            (email, password, display_name)
        )
        or {"id": 2},
    )

    response = client.post(
        "/inscription",
        data={
            "email": "alice@example.com",
            "password": "password-that-is-not-rendered",
            "display_name": "Alice",
        },
        follow_redirects=False,
    )

    assert response.status_code == 303
    assert response.headers["location"] == "/connexion?inscription=ok"
    assert calls == [
        ("alice@example.com", "password-that-is-not-rendered", "Alice")
    ]


def test_inscription_failure_preserves_email_without_password(
    client: TestClient,
    dependencies,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def fail_register(email: str, password: str, display_name: str) -> dict:
        raise dependencies[2](409, "Cette adresse email est déjà utilisée")

    monkeypatch.setattr(dependencies[1], "register", fail_register)

    response = client.post(
        "/inscription",
        data={
            "email": "alice@example.com",
            "password": "never-render-this",
            "display_name": "Alice",
        },
    )

    assert response.status_code == 409
    assert "alice@example.com" in response.text
    assert "Un compte existe déjà" in response.text
    assert "never-render-this" not in response.text


@pytest.mark.parametrize(
    ("target", "expected"),
    [
        ("/items/7?message=ok", "/items/7?message=ok"),
        ("https://example.com", "/items"),
        ("//example.com", "/items"),
        ("/\\example.com", "/items"),
        ("/%2f%2fexample.com", "/items"),
    ],
)
def test_chemin_local_empeche_les_redirections_externes(
    target: str,
    expected: str,
) -> None:
    assert chemin_local(target) == expected


def test_deconnexion_supprime_le_cookie_par_post(
    client: TestClient,
) -> None:
    response = client.post("/deconnexion", follow_redirects=False)

    assert response.status_code == 303
    assert response.headers["location"] == "/items"
    assert "access_token=" in response.headers["set-cookie"]
    assert "Max-Age=0" in response.headers["set-cookie"]
    assert client.get("/deconnexion").status_code == 405


def test_401_backend_redirige_vers_connexion_et_supprime_le_cookie(
    client: TestClient,
    dependencies,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def fail_list_items(*args, **kwargs):
        raise dependencies[2](401, "Could not validate credentials")

    monkeypatch.setattr(dependencies[1], "list_items", fail_list_items)
    client.cookies.set("access_token", "expired-token")

    response = client.get("/items", follow_redirects=False)

    assert response.status_code == 303
    assert response.headers["location"] == "/connexion?suivant=%2Fitems"
    assert "access_token=" in response.headers["set-cookie"]
    assert "Max-Age=0" in response.headers["set-cookie"]


def test_gabarit_affiche_le_lien_deconnexion_si_cookie_present(
    client: TestClient,
    dependencies,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(dependencies[1], "list_items", lambda limit=20: [])
    client.cookies.set("access_token", "some-token")

    response = client.get("/items")

    assert response.status_code == 200
    assert 'action="/deconnexion"' in response.text
    assert "Se déconnecter" in response.text
