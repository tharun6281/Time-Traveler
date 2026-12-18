import json
import sqlite3
from contextlib import asynccontextmanager

from fastapi import FastAPI, Header, HTTPException, Path as APIPath, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, field_validator

from auth import (
    authenticate_token,
    authenticate_user,
    issue_token,
    register_user,
    revoke_token,
)
from backend import answer_question
from db import DEFAULT_DB_PATH, get_messages, get_session, initialize_database


DATABASE_PATH = DEFAULT_DB_PATH
SUPPORTED_PERIODS = (
    "Apollo 11",
    "1776",
    "Ancient Period",
    "Industrial Period",
    "Modern Historical Period",
    "Future Period",
    "India 2050",
    "India 2100",
    "India 2200",
    "Tirumala Venkateswara Temple",
    "Ayodhya Kingdom",
    "Mithila Kingdom",
    "Chitrakoot Forest",
    "Panchavati",
    "Kishkindha Kingdom",
    "Rameswaram and Ram Setu",
    "Lanka Kingdom",
    "Rama Pattabhishekam",
    "Indian Freedom Struggle",
    "Independence in 1947",
)


class ChatRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    period: str = Field(min_length=1, max_length=100)
    session_id: str | None = None

    @field_validator("question", "period", mode="before")
    @classmethod
    def strip_request_text(cls, value):
        return value.strip() if isinstance(value, str) else value

    @field_validator("session_id")
    @classmethod
    def strip_session_id(cls, value):
        if value is None:
            return None
        value = value.strip()
        if not value:
            raise ValueError("Session ID must not be blank.")
        return value


@asynccontextmanager
async def lifespan(_app: FastAPI):
    initialize_database(DATABASE_PATH)
    yield


app = FastAPI(title="Time Traveler API", lifespan=lifespan)


@app.exception_handler(RequestValidationError)
async def validation_error_handler(
    _request: Request,
    error: RequestValidationError,
) -> JSONResponse:
    safe_errors = [
        {
            "loc": item["loc"],
            "msg": item["msg"],
            "type": item["type"],
        }
        for item in error.errors()
    ]
    return JSONResponse(status_code=422, content={"detail": safe_errors})


class RegisterRequest(BaseModel):
    username: str = Field(min_length=3, max_length=30)
    email: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=8, max_length=128)

    @field_validator("username", "email", mode="before")
    @classmethod
    def strip_register_fields(cls, value):
        return value.strip() if isinstance(value, str) else value


class LoginRequest(BaseModel):
    username_or_email: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=1, max_length=128)

    @field_validator("username_or_email", mode="before")
    @classmethod
    def strip_identifier(cls, value):
        return value.strip() if isinstance(value, str) else value


def _extract_bearer_token(authorization: str | None) -> str | None:
    if not isinstance(authorization, str):
        return None
    scheme, _, token = authorization.partition(" ")
    if scheme.lower() != "bearer" or not token.strip():
        return None
    return token.strip()


def _require_authenticated_user(authorization: str | None) -> dict[str, object]:
    token = _extract_bearer_token(authorization)
    if token is None:
        raise HTTPException(
            status_code=401,
            detail="Authentication required. Please log in first.",
        )
    try:
        user = authenticate_token(token, purpose="access", db_path=DATABASE_PATH)
    except sqlite3.Error:
        raise HTTPException(
            status_code=500,
            detail="Database operation failed.",
        ) from None
    if user is None:
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired access token.",
        )
    return user


@app.post("/api/auth/register")
def register_account(request: RegisterRequest) -> dict[str, object]:
    try:
        user = register_user(
            request.username,
            request.email,
            request.password,
            db_path=DATABASE_PATH,
        )
        access_token = issue_token(
            user["user_id"],
            purpose="access",
            db_path=DATABASE_PATH,
        )
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from None
    except sqlite3.Error:
        raise HTTPException(
            status_code=500,
            detail="Database operation failed.",
        ) from None

    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user_id": user["user_id"],
        "username": user["username"],
        "email": user["email"],
    }


@app.post("/api/auth/login")
def login_account(request: LoginRequest) -> dict[str, object]:
    try:
        user = authenticate_user(
            request.username_or_email,
            request.password,
            db_path=DATABASE_PATH,
        )
        access_token = issue_token(
            user["user_id"],
            purpose="access",
            db_path=DATABASE_PATH,
        )
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from None
    except PermissionError:
        raise HTTPException(
            status_code=401,
            detail="Invalid username/email or password.",
        ) from None
    except sqlite3.Error:
        raise HTTPException(
            status_code=500,
            detail="Database operation failed.",
        ) from None

    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user_id": user["user_id"],
        "username": user["username"],
        "email": user["email"],
    }


@app.post("/api/auth/logout")
def logout_account(
    authorization: str | None = Header(default=None),
) -> dict[str, str]:
    token = _extract_bearer_token(authorization)
    if token is None:
        raise HTTPException(
            status_code=401,
            detail="Authentication required.",
        )
    try:
        revoke_token(token, db_path=DATABASE_PATH)
    except sqlite3.Error:
        raise HTTPException(
            status_code=500,
            detail="Database operation failed.",
        ) from None
    return {"status": "logged_out"}


@app.post("/api/chat")
def create_chat(
    request: ChatRequest,
    authorization: str | None = Header(default=None),
) -> dict[str, object]:
    user = _require_authenticated_user(authorization)
    if request.period not in SUPPORTED_PERIODS:
        raise HTTPException(status_code=404, detail="Supported period not found.")

    if request.session_id is not None:
        try:
            session = get_session(request.session_id, DATABASE_PATH)
        except sqlite3.Error:
            raise HTTPException(
                status_code=500,
                detail="Database operation failed.",
            ) from None
        if session is None:
            raise HTTPException(status_code=404, detail="Session not found.")
        if session.get("user_id") != user["id"]:
            raise HTTPException(
                status_code=403,
                detail="Session belongs to another user.",
            )
        if session["period"] != request.period:
            raise HTTPException(
                status_code=422,
                detail="Session belongs to a different period.",
            )

    try:
        return answer_question(
            request.question,
            request.period,
            SUPPORTED_PERIODS,
            session_id=request.session_id,
            db_path=DATABASE_PATH,
            user_id=str(user["id"]),
        )
    except sqlite3.Error:
        raise HTTPException(
            status_code=500,
            detail="Database operation failed.",
        ) from None
    except PermissionError:
        raise HTTPException(
            status_code=403,
            detail="Session belongs to another user.",
        ) from None
    except RuntimeError:
        raise HTTPException(
            status_code=503,
            detail="AI service is unavailable or returned an invalid response.",
        ) from None
    except ValueError:
        raise HTTPException(
            status_code=422,
            detail="Chat request is invalid.",
        ) from None


@app.get("/api/sessions/{session_id}/messages")
def read_session_messages(
    session_id: str = APIPath(min_length=1, max_length=100),
    authorization: str | None = Header(default=None),
) -> dict[str, object]:
    user = _require_authenticated_user(authorization)
    session_id = session_id.strip()
    if not session_id:
        raise HTTPException(status_code=422, detail="Session ID must not be blank.")

    try:
        session = get_session(session_id, DATABASE_PATH)
        if session is None:
            raise HTTPException(status_code=404, detail="Session not found.")
        if session.get("user_id") != user["id"]:
            raise HTTPException(
                status_code=403,
                detail="Session belongs to another user.",
            )

        stored_messages = get_messages(session_id, DATABASE_PATH)
        messages = []
        for message in stored_messages:
            try:
                sources = json.loads(message["sources_json"])
            except (json.JSONDecodeError, TypeError, UnicodeDecodeError):
                raise HTTPException(
                    status_code=500,
                    detail="Stored message history is invalid.",
                ) from None
            if not isinstance(sources, list) or not all(
                isinstance(source, dict)
                and set(source) == {"id", "title", "citation"}
                and all(
                    isinstance(source[field], str) and source[field].strip()
                    for field in ("id", "title", "citation")
                )
                for source in sources
            ):
                raise HTTPException(
                    status_code=500,
                    detail="Stored message history is invalid.",
                )
            messages.append(
                {
                    "id": message["id"],
                    "role": message["role"],
                    "content": message["content"],
                    "response_type": message["response_type"],
                    "sources": sources,
                    "created_at": message["created_at"],
                }
            )
    except sqlite3.Error:
        raise HTTPException(
            status_code=500,
            detail="Database operation failed.",
        ) from None

    return {
        "session_id": session["id"],
        "period": session["period"],
        "messages": messages,
    }
