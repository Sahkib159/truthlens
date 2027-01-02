import importlib

from fastapi.testclient import TestClient


def _client_with_origins(monkeypatch, origins: str):
    monkeypatch.setenv("TRUTHLENS_CORS_ORIGINS", origins)
    import app.main as main

    importlib.reload(main)
    return TestClient(main.app)


def test_cors_allows_configured_origin_and_preflight(monkeypatch):
    client = _client_with_origins(monkeypatch, "https://truthlens.example")

    response = client.options(
        "/api/v1/analyses/image/inspect",
        headers={
            "Origin": "https://truthlens.example",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type",
        },
    )

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "https://truthlens.example"


def test_cors_does_not_allow_unlisted_origin(monkeypatch):
    client = _client_with_origins(monkeypatch, "https://truthlens.example")

    response = client.options(
        "/api/v1/analyses/image/inspect",
        headers={
            "Origin": "https://attacker.example",
            "Access-Control-Request-Method": "POST",
        },
    )

    assert "access-control-allow-origin" not in response.headers


def test_empty_cors_configuration_disables_cross_origin_access(monkeypatch):
    client = _client_with_origins(monkeypatch, "")

    response = client.options(
        "/api/v1/analyses/image/inspect",
        headers={
            "Origin": "https://truthlens.example",
            "Access-Control-Request-Method": "POST",
        },
    )

    assert "access-control-allow-origin" not in response.headers
