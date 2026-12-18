import hashlib
import hmac
import re
import secrets
from pathlib import Path

from db import (
    DEFAULT_DB_PATH,
    create_user,
    delete_auth_token,
    get_user_by_token_hash,
    get_user_by_username_or_email,
    save_auth_token,
)


USERNAME_PATTERN = re.compile(r"^[a-z0-9._-]{3,30}$")
EMAIL_PATTERN = re.compile(
    r"^[a-z0-9.!#$%&'*+/=?^_`{|}~-]+@[a-z0-9-]+(?:\.[a-z0-9-]+)+$"
)
ACCESS_TOKEN_TTL_SECONDS = 86400


def normalize_username(username: str) -> str:
    if not isinstance(username, str):
        raise ValueError("Username must be text.")
    cleaned = username.strip().lower()
    if not USERNAME_PATTERN.fullmatch(cleaned):
        raise ValueError(
            "Username must be 3–30 characters using letters, numbers, '.', '_', or '-'."
        )
    return cleaned


def normalize_email(email: str) -> str:
    if not isinstance(email, str):
        raise ValueError("Email must be text.")
    cleaned = email.strip().lower()
    if not cleaned or len(cleaned) > 254 or not EMAIL_PATTERN.fullmatch(cleaned):
        raise ValueError("Enter a valid email address.")
    return cleaned


def validate_password(password: str) -> str:
    if not isinstance(password, str) or len(password) < 8 or len(password) > 128:
        raise ValueError("Password must contain 8–128 characters.")
    return password


def hash_secret_value(secret_value: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(
        secret_value.encode("utf-8"),
        salt=salt,
        n=16384,
        r=8,
        p=1,
        dklen=32,
    )
    return f"scrypt${salt.hex()}${digest.hex()}"


def verify_secret_value(secret_value: str, stored_hash: str) -> bool:
    if not isinstance(secret_value, str) or not isinstance(stored_hash, str):
        return False
    parts = stored_hash.split("$")
    if len(parts) != 3 or parts[0] != "scrypt":
        return False
    try:
        salt = bytes.fromhex(parts[1])
        expected = bytes.fromhex(parts[2])
    except ValueError:
        return False
    candidate = hashlib.scrypt(
        secret_value.encode("utf-8"),
        salt=salt,
        n=16384,
        r=8,
        p=1,
        dklen=32,
    )
    return hmac.compare_digest(candidate, expected)


def hash_token(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def register_user(
    username: str,
    email: str,
    password: str,
    db_path: str | Path = DEFAULT_DB_PATH,
) -> dict[str, str]:
    normalized_username = normalize_username(username)
    normalized_email = normalize_email(email)
    valid_password = validate_password(password)
    password_hash = hash_secret_value(valid_password)

    user_id = create_user(
        username=normalized_username,
        email=normalized_email,
        password_hash=password_hash,
        db_path=db_path,
    )
    return {
        "user_id": user_id,
        "username": normalized_username,
        "email": normalized_email,
    }


def authenticate_user(
    username_or_email: str,
    password: str,
    db_path: str | Path = DEFAULT_DB_PATH,
) -> dict[str, str]:
    if not isinstance(username_or_email, str) or not username_or_email.strip():
        raise ValueError("Username or email must not be empty.")
    if not isinstance(password, str) or not password:
        raise ValueError("Password must not be empty.")

    cleaned_identifier = username_or_email.strip().lower()
    if "@" in cleaned_identifier:
        normalize_email(cleaned_identifier)
    else:
        normalize_username(cleaned_identifier)

    user = get_user_by_username_or_email(cleaned_identifier, db_path)
    if user is None or not verify_secret_value(password, str(user["password_hash"])):
        raise PermissionError("Invalid username/email or password.")
    return {
        "user_id": str(user["id"]),
        "username": str(user["username"]),
        "email": str(user.get("email") or ""),
    }


def issue_token(
    user_id: str,
    purpose: str = "access",
    ttl_seconds: int = ACCESS_TOKEN_TTL_SECONDS,
    db_path: str | Path = DEFAULT_DB_PATH,
) -> str:
    raw_token = secrets.token_urlsafe(32)
    save_auth_token(
        token_hash=hash_token(raw_token),
        user_id=user_id,
        purpose=purpose,
        ttl_seconds=ttl_seconds,
        db_path=db_path,
    )
    return raw_token


def authenticate_token(
    raw_token: str,
    purpose: str = "access",
    db_path: str | Path = DEFAULT_DB_PATH,
) -> dict[str, object] | None:
    if not isinstance(raw_token, str) or not raw_token.strip():
        return None
    return get_user_by_token_hash(hash_token(raw_token.strip()), purpose, db_path)


def revoke_token(
    raw_token: str,
    db_path: str | Path = DEFAULT_DB_PATH,
) -> None:
    if not isinstance(raw_token, str) or not raw_token.strip():
        return
    delete_auth_token(hash_token(raw_token.strip()), db_path)
