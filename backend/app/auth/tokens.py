from datetime import UTC, datetime, timedelta
from uuid import UUID

import jwt

from app.config import settings


def create_access_token(user_id: UUID, email: str) -> str:
    now = datetime.now(UTC)
    return jwt.encode(
        {
            "sub": str(user_id),
            "email": email,
            "iat": now,
            "exp": now + timedelta(minutes=settings.jwt_access_minutes),
            "iss": settings.jwt_issuer,
            "aud": settings.jwt_audience,
        },
        settings.jwt_secret,
        algorithm="HS256",
    )
