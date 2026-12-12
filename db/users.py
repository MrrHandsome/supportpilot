"""User authentication for SupportPilot."""

import sqlite3

import bcrypt

from db.database import get_connection


def authenticate(email: str, password: str) -> dict | None:
    """Return the user (without password hash) if email + password are correct, else None."""
    email = (email or "").strip().lower()
    if not email or not password:
        return None
    try:
        with get_connection() as conn:
            row = conn.execute(
                "SELECT user_id, name, email, role, password_hash FROM users WHERE email = ?",
                (email,),
            ).fetchone()
    except sqlite3.Error:
        return None

    if row and bcrypt.checkpw(
        password.encode("utf-8"), row["password_hash"].encode("utf-8")
    ):
        user = dict(row)
        user.pop("password_hash")
        return user
    return None
