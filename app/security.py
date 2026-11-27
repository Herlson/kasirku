"""Password hashing and signed-cookie sessions.

Deliberately uses ``bcrypt`` directly rather than ``passlib``: passlib 1.7.4
emits a version-detection warning against bcrypt >= 4.1, and we gain nothing
from the extra layer here.
"""

from __future__ import annotations

import bcrypt
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer

from app.config import SECRET_KEY, SESSION_MAX_AGE

_serializer = URLSafeTimedSerializer(SECRET_KEY, salt="kasirku-session")

# bcrypt silently truncates input beyond 72 bytes; reject instead of truncating
# so two different passwords can never hash to the same value.
BCRYPT_MAX_BYTES = 72


def hash_password(password: str) -> str:
    raw = password.encode("utf-8")
    if len(raw) > BCRYPT_MAX_BYTES:
        raise ValueError("Password terlalu panjang (maksimum 72 byte).")
    return bcrypt.hashpw(raw, bcrypt.gensalt()).decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    raw = password.encode("utf-8")
    if len(raw) > BCRYPT_MAX_BYTES:
        return False
    try:
        return bcrypt.checkpw(raw, password_hash.encode("utf-8"))
    except ValueError:
        # Malformed hash in the database — treat as a failed login, never a crash.
        return False


def encode_session(data: dict) -> str:
    return _serializer.dumps(data)


def decode_session(token: str, max_age: int = SESSION_MAX_AGE) -> dict | None:
    try:
        payload = _serializer.loads(token, max_age=max_age)
    except (BadSignature, SignatureExpired):
        return None
    return payload if isinstance(payload, dict) else None