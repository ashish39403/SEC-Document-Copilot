"""PostgreSQL integration checks, rolled back after each test."""

from contextlib import contextmanager
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

from app.config import settings
from app.database.session import get_engine
from app.main import app

pytestmark = pytest.mark.integration


@pytest.fixture
def client(monkeypatch):
    url = make_url(settings.sqlalchemy_database_url)
    if url.host not in ("127.0.0.1", "localhost") or url.port != 5433:
        pytest.fail("Integration tests require the local Docker database on port 5433")
    with get_engine().connect() as connection:
        transaction = connection.begin()

        @contextmanager
        def test_session():
            with Session(bind=connection, join_transaction_mode="create_savepoint",
                         expire_on_commit=False) as session:
                yield session

        monkeypatch.setattr("app.api.auth.get_session", test_session)
        monkeypatch.setattr("app.database.chats.get_session", test_session)
        with TestClient(app) as test_client:
            yield test_client
        transaction.rollback()


def test_registration_login_and_thread_ownership(client) -> None:
    password = "a long integration password"
    email = f"{uuid4()}@example.com"
    response = client.post("/auth/register", json={"email": email, "password": password})
    assert response.status_code == 201
    token = response.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    assert client.get("/auth/me", headers=headers).json()["email"] == email
    assert client.post("/auth/login", json={"email": email, "password": password}).status_code == 200
    assert client.post("/auth/login", json={"email": email, "password": "incorrect password"}).status_code == 401
    assert client.post("/auth/register", json={"email": email, "password": password}).status_code == 409
    thread = client.post("/chat/threads", json={}, headers=headers)
    assert thread.status_code == 200
    thread_id = thread.json()["id"]
    other = client.post("/auth/register", json={"email": f"{uuid4()}@example.com", "password": password})
    other_headers = {"Authorization": f"Bearer {other.json()['access_token']}"}
    assert client.get("/chat/threads", headers=other_headers).json()["threads"] == []
    assert client.get(f"/chat/threads/{thread_id}/messages", headers=other_headers).status_code == 404
    assert client.delete(f"/chat/threads/{thread_id}", headers=other_headers).status_code == 404
    assert client.delete(f"/chat/threads/{thread_id}", headers=headers).status_code == 204
