"""
Authentication module for XAI Audit Platform.
Handles user registration, login, JWT token generation, and SQLite user DB.
"""

import os
import sqlite3
import jwt
import bcrypt
from datetime import datetime, timedelta, timezone
from fastapi import HTTPException, Security, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
from typing import Optional

from backend.config import AUDIT_DB_PATH

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
SECRET_KEY = "xai-audit-platform-super-secret-key-change-in-prod"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24  # 24 hours

security = HTTPBearer(auto_error=False)

# Re-use the audit DB directory for the users DB
USERS_DB_PATH = os.path.join(os.path.dirname(AUDIT_DB_PATH), "users.db")

# ---------------------------------------------------------------------------
# Database Initialization
# ---------------------------------------------------------------------------
def _get_user_db() -> sqlite3.Connection:
    os.makedirs(os.path.dirname(USERS_DB_PATH), exist_ok=True)
    conn = sqlite3.connect(USERS_DB_PATH)
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            hashed_password TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'customer'
        );
    """)
    # Ensure the local development administrator always exists.
    cursor = conn.cursor()
    cursor.execute("SELECT id FROM users WHERE username = ?", ("admin",))
    if cursor.fetchone() is None:
        default_pwd = bcrypt.hashpw("admin123".encode("utf-8"), bcrypt.gensalt())
        conn.execute(
            "INSERT INTO users (username, hashed_password, role) VALUES (?, ?, ?)",
            ("admin", default_pwd.decode("utf-8"), "admin"),
        )
    conn.commit()
    return conn

# Initialize DB on load
_get_user_db().close()

# ---------------------------------------------------------------------------
# Schemas
# ---------------------------------------------------------------------------
class UserAuth(BaseModel):
    username: str
    password: str

class Token(BaseModel):
    access_token: str
    token_type: str
    username: str
    role: str

# ---------------------------------------------------------------------------
# Functions
# ---------------------------------------------------------------------------
def verify_password(plain_password: str, hashed_password: str) -> bool:
    return bcrypt.checkpw(plain_password.encode('utf-8'), hashed_password.encode('utf-8'))

def get_password_hash(password: str) -> str:
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(minutes=15)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

def get_user(username: str):
    conn = _get_user_db()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT id, username, hashed_password, role FROM users WHERE username = ?", (username,))
        row = cursor.fetchone()
        if row:
            return {"id": row[0], "username": row[1], "hashed_password": row[2], "role": row[3]}
        return None
    finally:
        conn.close()

def authenticate_user(credentials: HTTPAuthorizationCredentials = Security(security)):
    if not credentials:
        raise HTTPException(status_code=401, detail="Not authenticated")
    try:
        payload = jwt.decode(credentials.credentials, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        role: str = payload.get("role")
        if username is None or role is None:
            raise HTTPException(status_code=401, detail="Invalid token")
        return {"username": username, "role": role}
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")


def require_admin(current_user: dict = Depends(authenticate_user)) -> dict:
    """Allow audit access only to trusted administrative roles."""
    if current_user["role"] not in {"admin", "authority", "auditor"}:
        raise HTTPException(status_code=403, detail="Administrator access required")
    return current_user
