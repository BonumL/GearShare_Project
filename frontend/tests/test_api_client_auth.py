from typing import Any

from app.api_client import ApiClient


class FakeResponse:
    is_error = False
    content = b"{}"

    def json(self) -> dict[str, Any]:
        return {}


def test_token_is_sent_per_request_and_never_saved_on_the_client(
    monkeypatch,
) -> None:
    client = ApiClient("http://backend")
    requests: list[tuple[str, str, dict[str, Any]]] = []

    def request(method: str, url: str, **kwargs: Any) -> FakeResponse:
        requests.append((method, url, kwargs))
        return FakeResponse()

    monkeypatch.setattr(client._http, "request", request)

    client.create_item(
        "Vélo",
        None,
        8.5,
        True,
        token="alice-token",
    )
    client.list_reservations(1, token=None)

    assert requests[0][2]["headers"] == {
        "Authorization": "Bearer alice-token"
    }
    assert "headers" not in requests[1][2]


def test_login_uses_oauth_form_and_register_uses_json(monkeypatch) -> None:
    client = ApiClient("http://backend")
    requests: list[tuple[str, str, dict[str, Any]]] = []

    def request(method: str, url: str, **kwargs: Any) -> FakeResponse:
        requests.append((method, url, kwargs))
        return FakeResponse()

    monkeypatch.setattr(client._http, "request", request)

    client.login("alice@example.com", "password")
    client.register("alice@example.com", "password", "Alice")

    assert requests[0][1] == "/auth/login"
    assert requests[0][2]["data"] == {
        "username": "alice@example.com",
        "password": "password",
    }
    assert requests[1][1] == "/auth/register"
    assert requests[1][2]["json"] == {
        "email": "alice@example.com",
        "password": "password",
        "display_name": "Alice",
    }
