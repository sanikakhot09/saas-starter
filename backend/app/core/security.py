import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from uuid import UUID

import bcrypt
from jose import JWTError, jwt

from app.core.config import get_settings

ALGORITHM = "HS256"


def hash_password(password: str) -> str:
    material = hashlib.sha256(password.encode("utf-8")).hexdigest().encode("ascii")
    return bcrypt.hashpw(material, bcrypt.gensalt()).decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    try:
        material = hashlib.sha256(password.encode("utf-8")).hexdigest().encode("ascii")
        return bcrypt.checkpw(material, password_hash.encode("utf-8"))
    except ValueError:
        return False


def new_opaque_token() -> str:
    return secrets.token_urlsafe(48)


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def create_access_token(user_id: UUID, session_id: UUID) -> str:
    settings = get_settings()
    now = datetime.now(timezone.utc)
    return jwt.encode(
        {
            "sub": str(user_id),
            "sid": str(session_id),
            "token_use": "access",
            "iat": now,
            "exp": now + timedelta(minutes=settings.access_token_minutes),
        },
        settings.secret_key,
        algorithm=ALGORITHM,
    )


def decode_access_token(token: str) -> tuple[UUID, UUID] | None:
    try:
        payload = jwt.decode(token, get_settings().secret_key, algorithms=[ALGORITHM])
        if payload.get("token_use", "access") != "access":
            return None
        return UUID(payload["sub"]), UUID(payload["sid"])
    except (JWTError, KeyError, ValueError):
        return None

def create_refresh_token(user_id: UUID, session_id: UUID) -> str:
    settings = get_settings()
    now = datetime.now(timezone.utc)
    return jwt.encode(
        {
            "sub": str(user_id),
            "sid": str(session_id),
            "token_use": "refresh",
            "jti": secrets.token_urlsafe(32),
            "iat": now,
            "exp": now + timedelta(days=settings.refresh_token_days),
        },
        settings.secret_key,
        algorithm=ALGORITHM,
    )
def decode_refresh_token(token: str) -> tuple[UUID, UUID] | None:
    try:
        payload = jwt.decode(token, get_settings().secret_key, algorithms=[ALGORITHM])
        if payload.get("token_use") != "refresh":
            return None
        return UUID(payload["sub"]), UUID(payload["sid"])
    except (JWTError, KeyError, ValueError):
        return None
    
