import sqlite3
import os
from datetime import datetime

DB_PATH = os.path.join(
    os.path.dirname(os.path.dirname(__file__)), "data", "responses.db"
)


def _get_connection() -> sqlite3.Connection:
    """Returns a SQLite connection with row factory set."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Creates the data directory and responses table if they don't exist."""
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = _get_connection()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS responses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            action TEXT NOT NULL,
            resume_filename TEXT,
            job_description TEXT,
            response_text TEXT NOT NULL,
            llm_provider TEXT,
            llm_model TEXT
        )
    """)
    conn.commit()
    conn.close()


def save_response(
    action: str,
    resume_filename: str,
    job_description: str,
    response_text: str,
    llm_provider: str = "",
    llm_model: str = "",
) -> int:
    """Saves a response to the database. Returns the new row ID."""
    conn = _get_connection()
    cursor = conn.execute(
        """
        INSERT INTO responses (action, resume_filename, job_description, response_text, llm_provider, llm_model)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (
            action,
            resume_filename,
            job_description,
            response_text,
            llm_provider,
            llm_model,
        ),
    )
    conn.commit()
    row_id = cursor.lastrowid
    conn.close()
    return row_id


def get_responses(action: str | None = None, limit: int = 50) -> list[dict]:
    """Retrieves responses, optionally filtered by action type. Returns newest first."""
    conn = _get_connection()
    if action and action != "All":
        rows = conn.execute(
            "SELECT * FROM responses WHERE action = ? ORDER BY created_at DESC LIMIT ?",
            (action, limit),
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT * FROM responses ORDER BY created_at DESC LIMIT ?",
            (limit,),
        ).fetchall()
    conn.close()
    return [dict(row) for row in rows]


def get_response(response_id: int) -> dict | None:
    """Retrieves a single response by ID."""
    conn = _get_connection()
    row = conn.execute(
        "SELECT * FROM responses WHERE id = ?", (response_id,)
    ).fetchone()
    conn.close()
    return dict(row) if row else None


def delete_response(response_id: int) -> bool:
    """Deletes a response by ID. Returns True if a row was deleted."""
    conn = _get_connection()
    cursor = conn.execute("DELETE FROM responses WHERE id = ?", (response_id,))
    conn.commit()
    deleted = cursor.rowcount > 0
    conn.close()
    return deleted


def get_distinct_actions() -> list[str]:
    """Returns a list of distinct action types stored in the database."""
    conn = _get_connection()
    rows = conn.execute(
        "SELECT DISTINCT action FROM responses ORDER BY action"
    ).fetchall()
    conn.close()
    return [row["action"] for row in rows]
