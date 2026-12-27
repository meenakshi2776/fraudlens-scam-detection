import logging

import pytest

SCAM = "Dear customer, your account will be blocked. Update your PAN card at http://sbi-kyc.xyz/a"


def test_startup_and_health(client):
    assert client.get("/api/health").json() == {"status": "ok"}


@pytest.mark.parametrize(
    "path", ["/", "/message", "/url", "/history", "/how-it-works", "/about", "/privacy"]
)
def test_pages_render_with_author_and_disclaimer(client, path):
    response = client.get(path)
    assert response.status_code == 200
    assert "Meenakshi Singanamala" in response.text
    assert "cannot guarantee that a message or website is safe" in response.text


def test_message_endpoint(client):
    body = client.post("/api/messages/analyze", json={"text": SCAM}).json()
    assert body["category"] == "Critical Risk"
    assert {"model_probability", "rule_score", "indicators", "actions"} <= body.keys()


def test_url_endpoint(client):
    body = client.post("/api/urls/analyze", json={"url": "example.com"}).json()
    assert body["details"]["domain"] == "example.com"


@pytest.mark.parametrize(
    ("path", "body", "status"),
    [
        ("/api/messages/analyze", {"text": ""}, 422),
        ("/api/messages/analyze", {"text": "a" * 5001}, 422),
        ("/api/messages/analyze", {"text": "a" * 250_000}, 413),
        ("/api/messages/analyze", {}, 422),
        ("/api/urls/analyze", {"url": "nope"}, 422),
        ("/api/urls/analyze", {"url": ["x"]}, 422),
    ],
)
def test_bad_requests_get_a_readable_error(client, path, body, status):
    response = client.post(path, json=body)
    assert response.status_code == status
    assert isinstance(response.json()["detail"], str)


def test_history_round_trip(client):
    client.post("/api/messages/analyze", json={"text": SCAM})
    client.post(
        "/api/urls/analyze", json={"url": "https://example.com/private", "save_excerpt": True}
    )
    scans = client.get("/api/history").json()["scans"]
    assert [s["excerpt"] for s in scans] == ["example.com", None]

    assert len(client.get("/api/history?kind=url").json()["scans"]) == 1
    assert client.get("/api/history?category=Unknown").status_code == 422
    assert client.delete(f"/api/history/{scans[0]['id']}").status_code == 200
    assert client.delete(f"/api/history/{scans[0]['id']}").status_code == 404
    assert client.delete("/api/history").json() == {"deleted": 1}
    assert client.get("/api/history").json() == {"scans": []}


def test_message_text_is_not_stored_without_consent(client, settings):
    client.post("/api/messages/analyze", json={"text": SCAM + " marker-phrase"})
    assert b"marker-phrase" not in settings.database_path.read_bytes()


def test_session_cookie_is_protected(client):
    cookie = client.post("/api/messages/analyze", json={"text": SCAM}).headers["set-cookie"]
    assert "HttpOnly" in cookie and "SameSite=strict" in cookie


def test_security_headers(client):
    headers = client.get("/").headers
    assert "default-src 'self'" in headers["content-security-policy"]
    assert headers["x-content-type-options"] == "nosniff"


def test_unknown_pages(client):
    page = client.get("/missing")
    assert page.status_code == 404 and "Page not found" in page.text
    assert client.get("/api/missing").json() == {"detail": "Not Found"}


def test_unexpected_errors_are_logged_without_user_text(settings, engine, caplog, monkeypatch):
    from fastapi.testclient import TestClient

    from app.main import create_app

    def explode(text):
        raise RuntimeError(f"failed on {text}")

    monkeypatch.setattr(engine.messages, "analyse", explode)
    app = create_app(settings, engine)
    with (
        TestClient(app, raise_server_exceptions=False) as test_client,
        caplog.at_level(logging.ERROR),
    ):
        response = test_client.post("/api/messages/analyze", json={"text": "private words"})
    assert response.status_code == 500
    assert "RuntimeError on /api/messages/analyze" in caplog.text
    assert "private words" not in "".join(
        r.getMessage() for r in caplog.records if r.name == "fraudlens"
    )
