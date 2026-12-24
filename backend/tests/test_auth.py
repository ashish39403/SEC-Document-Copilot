from datetime import UTC, datetime, timedelta
from uuid import uuid4

import jwt
import pytest
from fastapi import HTTPException
from fastapi.security import HTTPAuthorizationCredentials
from fastapi.testclient import TestClient

from app.auth.dependencies import get_current_user
from app.auth.passwords import hash_password, verify_password
from app.auth.tokens import create_access_token
from app.config import settings
from app.main import app


def test_password_hashing() -> None:
    hashed = hash_password("a long test password")
    assert hashed != "a long test password"
    assert verify_password(hashed, "a long test password")
    assert not verify_password(hashed, "wrong password")
    assert not verify_password(None, "a long test password")


def test_jwt_round_trip() -> None:
    user_id = uuid4()
    token = create_access_token(user_id, "analyst@example.com")
    user = get_current_user(HTTPAuthorizationCredentials(scheme="Bearer", credentials=token))
    assert user.id == user_id
    assert user.email == "analyst@example.com"


def test_expired_and_invalid_tokens_are_rejected() -> None:
    token = jwt.encode(
        {"sub": str(uuid4()), "email": "a@example.com", "iat": datetime.now(UTC) - timedelta(hours=2),
         "exp": datetime.now(UTC) - timedelta(hours=1), "iss": settings.jwt_issuer,
         "aud": settings.jwt_audience},
        settings.jwt_secret, algorithm="HS256",
    )
    for value in (token, "invalid"):
        with pytest.raises(HTTPException) as error:
            get_current_user(HTTPAuthorizationCredentials(scheme="Bearer", credentials=value))
        assert error.value.status_code == 401


def test_private_routes_require_bearer_token() -> None:
    client = TestClient(app)
    assert client.get("/auth/me").status_code == 401
    assert client.get("/chat/threads").status_code == 401
