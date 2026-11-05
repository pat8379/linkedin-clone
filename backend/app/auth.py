from datetime import datetime, timedelta, timezone
from uuid import UUID

import jwt
from pwdlib import PasswordHash
from pwdlib.hashers.bcrypt import BcryptHasher

from app.config import get_settings

_hasher = PasswordHash((BcryptHasher(),))
_ALGORITHM = "HS256"
_TOKEN_DAYS = 7


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return _hasher.verify(password, password_hash)
    except Exception:
        return False


def create_token(user_id: UUID) -> str:
    expires = datetime.now(timezone.utc) + timedelta(days=_TOKEN_DAYS)
    return jwt.encode(
        {"sub": str(user_id), "exp": expires},
        get_settings().jwt_secret,
        algorithm=_ALGORITHM,
    )


def decode_token(token: str) -> UUID:
    payload = jwt.decode(token, get_settings().jwt_secret, algorithms=[_ALGORITHM])
    return UUID(payload["sub"])
