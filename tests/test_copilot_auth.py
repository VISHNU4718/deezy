import uuid

import pytest

from deezy.copilot.auth import hash_password, verify_password


@pytest.fixture(autouse=True)
def _sign_out(client):
    client.post("/api/copilot/auth/logout")
    yield
    client.post("/api/copilot/auth/logout")


def _email() -> str:
    return f"user-{uuid.uuid4().hex[:10]}@example.com"


def test_password_hash_is_not_stored_in_plaintext():
    hashed = hash_password("correct-horse")
    assert hashed != "correct-horse"
    assert verify_password("correct-horse", hashed)
    assert not verify_password("wrong-password", hashed)


def test_register_login_me_and_logout(client):
    email = _email()
    response = client.post(
        "/api/copilot/auth/register",
        json={"email": email, "password": "secret123", "name": "Vishnu"},
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["email"] == email
    assert "password" not in body
    assert client.cookies.get("deezy_token")

    me = client.get("/api/copilot/auth/me")
    assert me.status_code == 200
    assert me.json()["email"] == email

    client.post("/api/copilot/auth/logout")
    assert client.get("/api/copilot/auth/me").status_code == 401

    login = client.post("/api/copilot/auth/login", json={"email": email, "password": "secret123"})
    assert login.status_code == 200
    assert client.get("/api/copilot/auth/me").json()["email"] == email


def test_register_rejects_duplicate_and_short_password(client):
    email = _email()
    assert client.post("/api/copilot/auth/register", json={"email": email, "password": "short"}).status_code == 422
    assert client.post("/api/copilot/auth/register", json={"email": email, "password": "secret123"}).status_code == 200
    again = client.post("/api/copilot/auth/register", json={"email": email, "password": "secret123"})
    assert again.status_code == 409


def test_login_rejects_wrong_password(client):
    email = _email()
    client.post("/api/copilot/auth/register", json={"email": email, "password": "secret123"})
    client.post("/api/copilot/auth/logout")
    assert client.post("/api/copilot/auth/login", json={"email": email, "password": "nope-nope"}).status_code == 401
    assert client.get("/api/copilot/auth/me").status_code == 401


def test_protected_routes_require_auth(client):
    assert client.get("/api/copilot/applications").status_code == 401
    assert client.get("/api/copilot/profile/facts").status_code == 401
