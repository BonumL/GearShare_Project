import pytest
from fastapi.testclient import TestClient


def test_get_new_item_page_renders_form(client: TestClient) -> None:
    response = client.get("/items/new")

    assert response.status_code == 200
    assert 'action="/items"' in response.text


def test_create_item_redirects_and_defaults_unchecked_checkbox(
    client: TestClient, dependencies, monkeypatch: pytest.MonkeyPatch
) -> None:
    received: dict[str, object] = {}

    def create_item(**kwargs: object) -> dict[str, object]:
        received.update(kwargs)
        return {"id": 17}

    monkeypatch.setattr(dependencies[1], "create_item", create_item)
    client.cookies.set("access_token", "alice-token")

    response = client.post(
        "/items",
        data={"titre": "Perceuse", "description": "", "tarif_jour": "12.5"},
        follow_redirects=False,
    )

    assert response.status_code == 303
    assert response.headers["location"] == "/items/17"
    assert received == {
        "titre": "Perceuse",
        "description": None,
        "tarif_jour": 12.5,
        "disponible": False,
        "token": "alice-token",
    }


def test_backend_validation_error_rerenders_submitted_values(
    client: TestClient, dependencies, monkeypatch: pytest.MonkeyPatch
) -> None:
    def create_item(**kwargs: object) -> dict[str, object]:
        raise dependencies[2](
            422,
            [
                {
                    "loc": ["body", "titre"],
                    "msg": "String should have at least 3 characters",
                }
            ],
        )

    monkeypatch.setattr(dependencies[1], "create_item", create_item)

    response = client.post(
        "/items",
        data={
            "titre": "ab",
            "description": "Description saisie",
            "tarif_jour": "12.5",
            "disponible": "on",
        },
    )

    assert response.status_code == 422
    assert "titre: String should have at least 3 characters" in response.text
    assert 'value="ab"' in response.text
    assert "Description saisie" in response.text
    assert 'value="12.5"' in response.text
    assert 'name="disponible" type="checkbox" checked' in response.text


def test_non_validation_api_error_uses_global_handler(
    client: TestClient, dependencies, monkeypatch: pytest.MonkeyPatch
) -> None:
    def create_item(**kwargs: object) -> dict[str, object]:
        raise dependencies[2](503, "service unavailable")

    monkeypatch.setattr(dependencies[1], "create_item", create_item)

    response = client.post(
        "/items",
        data={"titre": "Perceuse", "tarif_jour": "12.5"},
    )

    assert response.status_code == 503
    assert "Le service est momentanément indisponible." in response.text
