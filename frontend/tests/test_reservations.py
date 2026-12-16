from datetime import date
from typing import Any

import pytest
from fastapi.testclient import TestClient


def _item() -> dict[str, Any]:
    return {
        "id": 7,
        "titre": "Perceuse",
        "description": None,
        "tarif_jour": 12.5,
        "disponible": True,
    }


def test_item_detail_lists_reservations_and_cancel_form(
    client: TestClient, dependencies, monkeypatch: pytest.MonkeyPatch
) -> None:
    received: dict[str, str | None] = {}
    monkeypatch.setattr(dependencies[1], "get_item", lambda item_id: _item())
    monkeypatch.setattr(
        dependencies[1],
        "list_reservations",
        lambda item_id, *, token: received.update(token=token) or [
            {
                "id": 9,
                "item_id": 7,
                "date_debut": "2026-09-01",
                "date_fin": "2026-09-05",
                "statut": "active",
            }
        ],
    )
    client.cookies.set("access_token", "alice-token")

    response = client.get("/items/7")

    assert response.status_code == 200
    assert "2026-09-01" in response.text
    assert 'action="/reservations/9"' in response.text
    assert 'name="statut" value="annulee"' in response.text
    assert 'name="item_id" value="7"' in response.text
    assert 'action="/items/7/reservations"' in response.text
    assert received == {"token": "alice-token"}


def test_create_reservation_redirects_to_item(
    client: TestClient, dependencies, monkeypatch: pytest.MonkeyPatch
) -> None:
    received: dict[str, object] = {}

    def create_reservation(
        item_id: int,
        date_debut: date,
        date_fin: date,
        *,
        token: str | None,
    ) -> dict:
        received.update(
            item_id=item_id,
            date_debut=date_debut,
            date_fin=date_fin,
            token=token,
        )
        return {}

    monkeypatch.setattr(dependencies[1], "create_reservation", create_reservation)
    client.cookies.set("access_token", "alice-token")

    response = client.post(
        "/items/7/reservations",
        data={"date_debut": "2026-09-01", "date_fin": "2026-09-05"},
        follow_redirects=False,
    )

    assert response.status_code == 303
    assert response.headers["location"] == (
        "/items/7?message=reservation-created"
    )
    assert received == {
        "item_id": 7,
        "date_debut": date(2026, 9, 1),
        "date_fin": date(2026, 9, 5),
        "token": "alice-token",
    }


def test_reservation_validation_error_preserves_dates(
    client: TestClient, dependencies, monkeypatch: pytest.MonkeyPatch
) -> None:
    def create_reservation(
        item_id: int,
        date_debut: date,
        date_fin: date,
        *,
        token: str | None,
    ) -> dict:
        raise dependencies[2](
            422,
            [
                {
                    "loc": ["body", "date_fin"],
                    "msg": "date_fin doit être postérieure à date_debut.",
                }
            ],
        )

    monkeypatch.setattr(dependencies[1], "create_reservation", create_reservation)
    monkeypatch.setattr(dependencies[1], "get_item", lambda item_id: _item())
    monkeypatch.setattr(
        dependencies[1],
        "list_reservations",
        lambda item_id, *, token: [],
    )

    response = client.post(
        "/items/7/reservations",
        data={"date_debut": "2026-09-05", "date_fin": "2026-09-01"},
    )

    assert response.status_code == 422
    assert "date_fin: date_fin doit être postérieure à date_debut." in response.text
    assert 'value="2026-09-05"' in response.text
    assert 'value="2026-09-01"' in response.text


def test_cancel_reservation_posts_status_to_api_and_redirects(
    client: TestClient, dependencies, monkeypatch: pytest.MonkeyPatch
) -> None:
    received: dict[str, object] = {}

    def cancel_reservation(
        reservation_id: int,
        statut: str,
        *,
        token: str | None,
    ) -> dict:
        received.update(
            reservation_id=reservation_id,
            statut=statut,
            token=token,
        )
        return {}

    monkeypatch.setattr(dependencies[1], "cancel_reservation", cancel_reservation)
    client.cookies.set("access_token", "alice-token")

    response = client.post(
        "/reservations/9",
        data={"statut": "annulee", "item_id": "7"},
        follow_redirects=False,
    )

    assert response.status_code == 303
    assert response.headers["location"] == "/items/7?message=reservation-cancelled"
    assert received == {
        "reservation_id": 9,
        "statut": "annulee",
        "token": "alice-token",
    }


def test_already_cancelled_reservation_shows_message(
    client: TestClient, dependencies, monkeypatch: pytest.MonkeyPatch
) -> None:
    def cancel_reservation(
        reservation_id: int,
        statut: str,
        *,
        token: str | None,
    ) -> dict:
        raise dependencies[2](409, "Réservation déjà annulée.")

    monkeypatch.setattr(dependencies[1], "cancel_reservation", cancel_reservation)
    monkeypatch.setattr(dependencies[1], "get_item", lambda item_id: _item())
    monkeypatch.setattr(
        dependencies[1],
        "list_reservations",
        lambda item_id, *, token: [],
    )

    response = client.post(
        "/reservations/9",
        data={"statut": "annulee", "item_id": "7"},
    )

    assert response.status_code == 200
    assert "Cette réservation est déjà annulée." in response.text
