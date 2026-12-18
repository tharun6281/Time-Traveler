import json
import sqlite3
from contextlib import closing
from datetime import datetime, timedelta, timezone
from pathlib import Path
from uuid import uuid4


DEFAULT_DB_PATH = Path(__file__).with_name("time_traveler.db")

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id TEXT PRIMARY KEY,
    username TEXT NOT NULL UNIQUE,
    email TEXT UNIQUE,
    password_hash TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS auth_tokens (
    token_hash TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    purpose TEXT NOT NULL DEFAULT 'access' CHECK (purpose IN ('challenge', 'access')),
    expires_at TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS sessions (
    id TEXT PRIMARY KEY,
    period TEXT NOT NULL,
    user_id TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS documents (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    citation TEXT NOT NULL,
    source_url TEXT,
    verified_at TEXT NOT NULL,
    file_path TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS document_chunks (
    id INTEGER PRIMARY KEY,
    document_id TEXT NOT NULL,
    chunk_index INTEGER NOT NULL CHECK (chunk_index >= 0),
    text TEXT NOT NULL,
    UNIQUE (document_id, chunk_index),
    FOREIGN KEY (document_id) REFERENCES documents(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS messages (
    id INTEGER PRIMARY KEY,
    session_id TEXT NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('user', 'assistant')),
    content TEXT NOT NULL,
    response_type TEXT CHECK (
        response_type IS NULL OR
        response_type IN ('documented_fact', 'fictional_dialogue', 'mixed', 'none')
    ),
    sources_json TEXT NOT NULL DEFAULT '[]',
    created_at TEXT NOT NULL,
    FOREIGN KEY (session_id) REFERENCES sessions(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_messages_session_created
    ON messages(session_id, created_at, id);
CREATE INDEX IF NOT EXISTS idx_chunks_document
    ON document_chunks(document_id, chunk_index);
CREATE INDEX IF NOT EXISTS idx_tokens_user
    ON auth_tokens(user_id, purpose);
"""


def get_connection(
    db_path: str | Path = DEFAULT_DB_PATH,
) -> sqlite3.Connection:
    connection = sqlite3.connect(db_path)
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def initialize_database(db_path: str | Path = DEFAULT_DB_PATH) -> None:
    connection = get_connection(db_path)
    try:
        connection.executescript(SCHEMA)
        user_columns = {
            row[1]
            for row in connection.execute("PRAGMA table_info(users)").fetchall()
        }
        if "email" not in user_columns:
            connection.execute("ALTER TABLE users ADD COLUMN email TEXT")
        connection.execute(
            "CREATE UNIQUE INDEX IF NOT EXISTS idx_users_email "
            "ON users(email) WHERE email IS NOT NULL"
        )
        session_columns = {
            row[1]
            for row in connection.execute("PRAGMA table_info(sessions)").fetchall()
        }
        if "user_id" not in session_columns:
            connection.execute(
                "ALTER TABLE sessions ADD COLUMN user_id TEXT REFERENCES users(id) ON DELETE CASCADE"
            )
        connection.commit()
    finally:
        connection.close()


def create_user(
    username: str,
    email: str,
    password_hash: str,
    db_path: str | Path = DEFAULT_DB_PATH,
) -> str:
    if not isinstance(username, str) or not username.strip():
        raise ValueError("Username must not be empty.")
    if not isinstance(email, str) or not email.strip():
        raise ValueError("Email must not be empty.")
    if not isinstance(password_hash, str) or not password_hash:
        raise ValueError("Password hash must not be empty.")

    normalized_username = username.strip().lower()
    normalized_email = email.strip().lower()
    user_id = str(uuid4())
    timestamp = datetime.now(timezone.utc).isoformat()
    with closing(get_connection(db_path)) as connection:
        connection.row_factory = sqlite3.Row
        existing_username = connection.execute(
            "SELECT 1 FROM users WHERE username = ?",
            (normalized_username,),
        ).fetchone()
        if existing_username is not None:
            raise ValueError("An account with that username already exists.")
        existing_email = connection.execute(
            "SELECT 1 FROM users WHERE email = ?",
            (normalized_email,),
        ).fetchone()
        if existing_email is not None:
            raise ValueError("An account with that email already exists.")

        user_columns = {
            row[1]
            for row in connection.execute("PRAGMA table_info(users)").fetchall()
        }
        try:
            with connection:
                if "totp_secret" in user_columns:
                    connection.execute(
                        """
                        INSERT INTO users (
                            id, username, email, password_hash, totp_secret, created_at
                        )
                        VALUES (?, ?, ?, ?, '', ?)
                        """,
                        (
                            user_id,
                            normalized_username,
                            normalized_email,
                            password_hash,
                            timestamp,
                        ),
                    )
                else:
                    connection.execute(
                        """
                        INSERT INTO users (
                            id, username, email, password_hash, created_at
                        )
                        VALUES (?, ?, ?, ?, ?)
                        """,
                        (
                            user_id,
                            normalized_username,
                            normalized_email,
                            password_hash,
                            timestamp,
                        ),
                    )
        except sqlite3.IntegrityError:
            raise ValueError(
                "An account with that username or email already exists."
            ) from None
    return user_id


def get_user_by_username(
    username: str,
    db_path: str | Path = DEFAULT_DB_PATH,
) -> dict[str, object] | None:
    if not isinstance(username, str) or not username.strip():
        return None
    with closing(get_connection(db_path)) as connection:
        connection.row_factory = sqlite3.Row
        row = connection.execute(
            """
            SELECT id, username, email, password_hash, created_at
            FROM users
            WHERE username = ?
            """,
            (username.strip().lower(),),
        ).fetchone()
    return dict(row) if row is not None else None


def get_user_by_email(
    email: str,
    db_path: str | Path = DEFAULT_DB_PATH,
) -> dict[str, object] | None:
    if not isinstance(email, str) or not email.strip():
        return None
    with closing(get_connection(db_path)) as connection:
        connection.row_factory = sqlite3.Row
        row = connection.execute(
            """
            SELECT id, username, email, password_hash, created_at
            FROM users
            WHERE email = ?
            """,
            (email.strip().lower(),),
        ).fetchone()
    return dict(row) if row is not None else None


def get_user_by_username_or_email(
    identifier: str,
    db_path: str | Path = DEFAULT_DB_PATH,
) -> dict[str, object] | None:
    if not isinstance(identifier, str) or not identifier.strip():
        return None
    cleaned = identifier.strip().lower()
    with closing(get_connection(db_path)) as connection:
        connection.row_factory = sqlite3.Row
        row = connection.execute(
            """
            SELECT id, username, email, password_hash, created_at
            FROM users
            WHERE username = ? OR email = ?
            """,
            (cleaned, cleaned),
        ).fetchone()
    return dict(row) if row is not None else None


def get_user_by_id(
    user_id: str,
    db_path: str | Path = DEFAULT_DB_PATH,
) -> dict[str, object] | None:
    if not isinstance(user_id, str) or not user_id.strip():
        return None
    with closing(get_connection(db_path)) as connection:
        connection.row_factory = sqlite3.Row
        row = connection.execute(
            """
            SELECT id, username, email, password_hash, created_at
            FROM users
            WHERE id = ?
            """,
            (user_id.strip(),),
        ).fetchone()
    return dict(row) if row is not None else None


def save_auth_token(
    token_hash: str,
    user_id: str,
    purpose: str,
    ttl_seconds: int,
    db_path: str | Path = DEFAULT_DB_PATH,
) -> None:
    now = datetime.now(timezone.utc)
    expires_at = (now + timedelta(seconds=ttl_seconds)).isoformat()
    with closing(get_connection(db_path)) as connection:
        with connection:
            connection.execute(
                """
                INSERT INTO auth_tokens (token_hash, user_id, purpose, expires_at, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (token_hash, user_id, purpose, expires_at, now.isoformat()),
            )


def get_user_by_token_hash(
    token_hash: str,
    purpose: str,
    db_path: str | Path = DEFAULT_DB_PATH,
) -> dict[str, object] | None:
    now_iso = datetime.now(timezone.utc).isoformat()
    with closing(get_connection(db_path)) as connection:
        connection.row_factory = sqlite3.Row
        row = connection.execute(
            """
            SELECT u.id, u.username, u.email, t.expires_at
            FROM auth_tokens AS t
            JOIN users AS u ON u.id = t.user_id
            WHERE t.token_hash = ? AND t.purpose = ?
            """,
            (token_hash, purpose),
        ).fetchone()
        if row is None:
            return None
        if str(row["expires_at"]) <= now_iso:
            with connection:
                connection.execute(
                    "DELETE FROM auth_tokens WHERE token_hash = ?",
                    (token_hash,),
                )
            return None
    return {
        "id": str(row["id"]),
        "username": str(row["username"]),
        "email": row["email"],
    }


def delete_auth_token(
    token_hash: str,
    db_path: str | Path = DEFAULT_DB_PATH,
) -> None:
    with closing(get_connection(db_path)) as connection:
        with connection:
            connection.execute(
                "DELETE FROM auth_tokens WHERE token_hash = ?",
                (token_hash,),
            )


def create_session(
    period: str,
    db_path: str | Path = DEFAULT_DB_PATH,
    user_id: str | None = None,
) -> str:
    if not isinstance(period, str) or not 1 <= len(period.strip()) <= 100:
        raise ValueError("Period must contain 1–100 characters.")

    session_id = str(uuid4())
    timestamp = datetime.now(timezone.utc).isoformat()
    with closing(get_connection(db_path)) as connection:
        with connection:
            connection.execute(
                """
                INSERT INTO sessions (id, period, user_id, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (session_id, period.strip(), user_id, timestamp, timestamp),
            )
    return session_id


def save_message(
    session_id: str,
    role: str,
    content: str,
    response_type: str | None = None,
    sources_json: str = "[]",
    db_path: str | Path = DEFAULT_DB_PATH,
) -> int:
    if not isinstance(session_id, str) or not session_id.strip():
        raise ValueError("Session ID must not be empty.")
    session_id = session_id.strip()
    if role not in ("user", "assistant"):
        raise ValueError("Message role must be user or assistant.")
    if not isinstance(content, str) or not content.strip():
        raise ValueError("Message content must not be empty.")
    if response_type not in (
        None,
        "documented_fact",
        "fictional_dialogue",
        "mixed",
        "none",
    ):
        raise ValueError("Message response type is invalid.")
    if not isinstance(sources_json, str):
        raise ValueError("Source references must be JSON text.")

    try:
        sources = json.loads(sources_json)
    except json.JSONDecodeError:
        raise ValueError("Source references must be valid JSON.") from None
    if not isinstance(sources, list):
        raise ValueError("Source references must be a JSON list.")
    if not all(
        isinstance(source, dict)
        and set(source) == {"id", "title", "citation"}
        and all(
            isinstance(source[field], str)
            for field in ("id", "title", "citation")
        )
        for source in sources
    ):
        raise ValueError("Source references do not match the required fields.")
    if role == "user" and (response_type is not None or sources):
        raise ValueError("User messages cannot have a response type or sources.")

    timestamp = datetime.now(timezone.utc).isoformat()
    with closing(get_connection(db_path)) as connection:
        with connection:
            cursor = connection.execute(
                """
                INSERT INTO messages (
                    session_id, role, content, response_type, sources_json, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    session_id,
                    role,
                    content.strip(),
                    response_type,
                    sources_json,
                    timestamp,
                ),
            )
            connection.execute(
                "UPDATE sessions SET updated_at = ? WHERE id = ?",
                (timestamp, session_id),
            )
            return cursor.lastrowid


def get_session(
    session_id: str,
    db_path: str | Path = DEFAULT_DB_PATH,
) -> dict[str, str | None] | None:
    if not isinstance(session_id, str) or not session_id.strip():
        raise ValueError("Session ID must not be empty.")
    session_id = session_id.strip()
    with closing(get_connection(db_path)) as connection:
        connection.row_factory = sqlite3.Row
        row = connection.execute(
            """
            SELECT id, period, user_id, created_at, updated_at
            FROM sessions
            WHERE id = ?
            """,
            (session_id,),
        ).fetchone()
    return dict(row) if row is not None else None


def get_messages(
    session_id: str,
    db_path: str | Path = DEFAULT_DB_PATH,
) -> list[dict[str, object]]:
    if not isinstance(session_id, str) or not session_id.strip():
        raise ValueError("Session ID must not be empty.")
    session_id = session_id.strip()
    with closing(get_connection(db_path)) as connection:
        connection.row_factory = sqlite3.Row
        rows = connection.execute(
            """
            SELECT id, session_id, role, content, response_type,
                   sources_json, created_at
            FROM messages
            WHERE session_id = ?
            ORDER BY created_at, id
            """,
            (session_id,),
        ).fetchall()
    return [dict(row) for row in rows]


def get_document_chunks(
    db_path: str | Path = DEFAULT_DB_PATH,
) -> list[dict[str, object]]:
    with closing(get_connection(db_path)) as connection:
        connection.row_factory = sqlite3.Row
        rows = connection.execute(
            """
            SELECT c.document_id, d.title, d.citation, c.chunk_index, c.text
            FROM document_chunks AS c
            JOIN documents AS d ON d.id = c.document_id
            ORDER BY c.document_id, c.chunk_index
            """
        ).fetchall()
    return [dict(row) for row in rows]


def get_timeline_chunks(
    terms: list[str],
    db_path: str | Path = DEFAULT_DB_PATH,
) -> list[dict[str, object]]:
    if not isinstance(terms, list) or not terms or not all(
        isinstance(term, str) and term.isascii() and term.isalnum()
        for term in terms
    ):
        raise ValueError("Timeline search terms must be non-empty ASCII words.")

    conditions = " OR ".join("lower(c.text) LIKE ?" for _ in terms)
    parameters = tuple(f"%{term.lower()}%" for term in terms)
    database_uri = f"{Path(db_path).resolve().as_uri()}?mode=ro"
    with closing(sqlite3.connect(database_uri, uri=True)) as connection:
        connection.execute("PRAGMA query_only = ON")
        connection.row_factory = sqlite3.Row
        rows = connection.execute(
            f"""
            SELECT c.document_id, d.title, d.citation, c.chunk_index, c.text
            FROM document_chunks AS c
            JOIN documents AS d ON d.id = c.document_id
            WHERE {conditions}
            ORDER BY c.document_id, c.chunk_index
            """,
            parameters,
        ).fetchall()
    return [dict(row) for row in rows]


def save_document(
    document_id: str,
    title: str,
    citation: str,
    source_url: str | None,
    verified_at: str,
    file_path: str,
    chunks: list[str],
    db_path: str | Path = DEFAULT_DB_PATH,
) -> None:
    required_values = (document_id, title, citation, verified_at, file_path)
    if not all(isinstance(value, str) and value.strip() for value in required_values):
        raise ValueError("Document metadata fields must not be empty.")
    if source_url is not None and not isinstance(source_url, str):
        raise ValueError("Source URL must be text or null.")
    if not isinstance(chunks, list) or not chunks or not all(
        isinstance(chunk, str) and chunk.strip() for chunk in chunks
    ):
        raise ValueError("Document chunks must contain non-empty text.")

    with closing(get_connection(db_path)) as connection:
        with connection:
            connection.execute(
                """
                INSERT INTO documents (
                    id, title, citation, source_url, verified_at, file_path
                )
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    title = excluded.title,
                    citation = excluded.citation,
                    source_url = excluded.source_url,
                    verified_at = excluded.verified_at,
                    file_path = excluded.file_path
                """,
                (
                    document_id,
                    title.strip(),
                    citation.strip(),
                    source_url,
                    verified_at,
                    file_path,
                ),
            )
            connection.execute(
                "DELETE FROM document_chunks WHERE document_id = ?",
                (document_id,),
            )
            connection.executemany(
                """
                INSERT INTO document_chunks (document_id, chunk_index, text)
                VALUES (?, ?, ?)
                """,
                [
                    (document_id, index, chunk)
                    for index, chunk in enumerate(chunks)
                ],
            )
