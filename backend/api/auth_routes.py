"""Login routes: register, login, logout, and current user."""
from contextlib import closing
from pathlib import Path

from fastapi import APIRouter, Header, HTTPException
from pydantic import BaseModel, Field

from backend.database import get_connection
from backend.services.auth_service import (
    authenticate_user,
    create_session,
    delete_session,
    register_user,
    session_user_id,
)

# Routes pass this path to the service. Tests replace it with a temporary file.
DB_PATH: Path = Path(__file__).resolve().parents[2] / "storage" / "app.db"

auth_router = APIRouter(prefix="/api/v1/auth", tags=["Auth"])


class RegisterRequest(BaseModel):
    email: str = Field(..., min_length=5, max_length=254)
    display_name: str = Field(..., min_length=2, max_length=100)
    password: str = Field(..., min_length=8, max_length=200)


class LoginRequest(BaseModel):
    email: str = Field(..., min_length=5, max_length=254)
    password: str = Field(..., min_length=1, max_length=200)


class UserResponse(BaseModel):
    id: int
    email: str
    display_name: str


class TokenResponse(BaseModel):
    token: str
    user: UserResponse


def _bearer_token(authorization: str | None) -> str:
    """Return the token from 'Authorization: Bearer <token>', or an empty string."""
    if not authorization or not authorization.startswith("Bearer "):
        return ""
    return authorization[len("Bearer "):].strip()


def _current_user_id(authorization: str | None) -> int:
    """Return the logged-in user's ID, or raise 401."""
    user_id = session_user_id(_bearer_token(authorization), DB_PATH)
    if user_id is None:
        raise HTTPException(status_code=401, detail="Please log in again.")
    return user_id


def _load_user(user_id: int) -> UserResponse:
    """Read the user's public details. Passwords are never returned."""
    with closing(get_connection(DB_PATH)) as db:
        row = db.execute(
            "SELECT id, email, display_name FROM users WHERE id = ?",
            (user_id,),
        ).fetchone()
    if row is None:
        raise HTTPException(status_code=401, detail="Please log in again.")
    return UserResponse(id=int(row[0]), email=row[1], display_name=row[2])


@auth_router.post("/register", response_model=TokenResponse, status_code=201)
def register(body: RegisterRequest) -> TokenResponse:
    try:
        user_id = register_user(body.email, body.display_name, body.password, DB_PATH)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    token = create_session(user_id, DB_PATH)
    return TokenResponse(token=token, user=_load_user(user_id))


@auth_router.post("/login", response_model=TokenResponse)
def login(body: LoginRequest) -> TokenResponse:
    user_id = authenticate_user(body.email, body.password, DB_PATH)
    if user_id is None:
        # Same message for wrong password and unknown email, so attackers learn nothing.
        raise HTTPException(status_code=401, detail="Email or password is incorrect.")
    token = create_session(user_id, DB_PATH)
    return TokenResponse(token=token, user=_load_user(user_id))


@auth_router.post("/logout", status_code=204)
def logout(authorization: str | None = Header(default=None)) -> None:
    delete_session(_bearer_token(authorization), DB_PATH)


@auth_router.get("/me", response_model=UserResponse)
def me(authorization: str | None = Header(default=None)) -> UserResponse:
    return _load_user(_current_user_id(authorization))