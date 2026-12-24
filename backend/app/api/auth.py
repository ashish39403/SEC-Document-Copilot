from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.auth.dependencies import CurrentUser, get_current_user, unauthorized
from app.auth.passwords import hash_password, verify_password
from app.auth.tokens import create_access_token
from app.database.models import User
from app.database.session import get_session

router = APIRouter(prefix="/auth", tags=["auth"])


class Credentials(BaseModel):
    email: EmailStr
    password: str = Field(min_length=12, max_length=128)


class AccountResponse(BaseModel):
    id: str
    email: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: AccountResponse


def token_response(user: User) -> TokenResponse:
    return TokenResponse(
        access_token=create_access_token(user.id, user.email),
        user=AccountResponse(id=str(user.id), email=user.email),
    )


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(body: Credentials) -> TokenResponse:
    user = User(email=body.email.lower(), password_hash=hash_password(body.password))
    with get_session() as session:
        session.add(user)
        try:
            session.commit()
        except IntegrityError as exc:
            session.rollback()
            raise HTTPException(
                status_code=409, detail="Email already registered"
            ) from exc
        return token_response(user)


@router.post("/login")
def login(body: Credentials) -> TokenResponse:
    with get_session() as session:
        user = session.scalar(select(User).where(User.email == body.email.lower()))
        if not verify_password(user.password_hash if user else None, body.password):
            raise unauthorized()
        return token_response(user)


@router.get("/me")
def me(user: CurrentUser = Depends(get_current_user)) -> AccountResponse:
    return AccountResponse(id=str(user.id), email=user.email)
