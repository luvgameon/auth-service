import datetime
import jwt
from pathlib import Path
from app.core.config import settings

from pwdlib import PasswordHash
import uuid

password_hasher = PasswordHash.recommended()


def hash_password(password: str) -> str:

    return password_hasher.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:

    return password_hasher.verify(plain_password, hashed_password)


def create_access_token(user_id: uuid.UUID, session_id: uuid.UUID) -> str:
    current_time = datetime.datetime.now(datetime.timezone.utc)
    expire_at = current_time + datetime.timedelta(
        minutes=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES
    )

    payload = {
        "sub": str(user_id),
        "sid": str(session_id),
        "iss": settings.JWT_ISSUER,
        "aud": settings.JWT_AUDIENCE,
        "iat": current_time,
        "nbf": current_time,
        "exp": expire_at,
        "jti": str(uuid.uuid4()),
        "token_type": "access",
    }

    private_key = Path(settings.JWT_PRIVATE_KEY_PATH).read_text(encoding="utf-8")

    return jwt.encode(payload, private_key, algorithm=settings.JWT_ALGORITHM)


def decode_access_token(token: str) -> dict:

    public_key = Path(settings.JWT_PUBLIC_KEY_PATH).read_text(encoding="utf-8")
    payload = jwt.decode(
        token,
        public_key,
        algorithms=[settings.JWT_ALGORITHM],
        audience=settings.JWT_AUDIENCE,
        issuer=settings.JWT_ISSUER,
        options={
            "require": [
                "sub",
                "sid",
                "iss",
                "aud",
                "iat",
                "nbf",
                "exp",
                "jti",
                "token_type",
            ]
        },
    )

    if payload.get("token_type") != "access":
        raise jwt.InvalidTokenError("Invalid token type")

    return payload
