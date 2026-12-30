import uuid

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Annotated

import jwt

from fastapi import Depends, HTTPException, status
from fastapi.security import (
    HTTPBearer,
    HTTPAuthorizationCredentials,
)

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import decode_access_token
from app.db.session import get_db
from app.models.session import UserSession
from app.models.user import User

# ============================================================
# Authentication Configuration
# ============================================================

bearer_scheme = HTTPBearer(auto_error=False)


# ============================================================
# Authenticated Session DTO
# ============================================================


@dataclass(frozen=True, slots=True)
class AuthenticatedSession:
    """
    Represents an authenticated user and their active session.

    Attributes:
        user: Authenticated database user.
        session_id: Validated session UUID.
    """

    user: User
    session_id: uuid.UUID


# ============================================================
# Authentication Exception
# ============================================================


def authentication_exception() -> HTTPException:
    """
    Return a standardized HTTP 401 authentication error.

    A generic message prevents disclosure of sensitive
    account or session information.
    """

    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid, expired, or revoked access token",
        headers={"WWW-Authenticate": "Bearer"},
    )


# ============================================================
# Authenticated Session Dependency
# ============================================================


async def get_authenticated_session(
    credentials: Annotated[
        HTTPAuthorizationCredentials | None,
        Depends(bearer_scheme),
    ],
    db: Annotated[
        AsyncSession,
        Depends(get_db),
    ],
) -> AuthenticatedSession:
    """
    Validate JWT authentication and the associated database session.

    Validation:
        1. Validate Bearer authorization.
        2. Verify JWT signature, issuer, audience, and expiration.
        3. Extract user and session UUIDs.
        4. Verify user exists and is active.
        5. Verify account is not temporarily locked.
        6. Verify session exists and belongs to the user.
        7. Verify session is not revoked.
        8. Verify session has not expired.

    Returns:
        AuthenticatedSession containing the user and session ID.

    Raises:
        HTTPException(401): Authentication or session validation fails.

    Database errors are intentionally propagated rather than
    being converted into authentication failures.
    """

    # --------------------------------------------------------
    # Step 1: Validate Authorization Header
    # --------------------------------------------------------

    if (
        credentials is None
        or credentials.scheme.lower() != "bearer"
        or not credentials.credentials
    ):
        raise authentication_exception()

    # --------------------------------------------------------
    # Step 2: Decode JWT and Validate Claims
    # --------------------------------------------------------

    try:
        payload = decode_access_token(credentials.credentials)

        user_id = uuid.UUID(payload["sub"])

        session_id = uuid.UUID(payload["sid"])

    except (
        jwt.InvalidTokenError,
        ValueError,
        KeyError,
        TypeError,
        AttributeError,
    ) as exc:
        raise authentication_exception() from exc

    current_time = datetime.now(timezone.utc)

    # --------------------------------------------------------
    # Step 3: Retrieve User and Validate Active Session
    # --------------------------------------------------------

    statement = (
        select(User, UserSession)
        .join(
            UserSession,
            UserSession.user_id == User.id,
        )
        .where(
            User.id == user_id,
            UserSession.id == session_id,
            User.is_active.is_(True),
            UserSession.revoked_at.is_(None),
            UserSession.expires_at > current_time,
        )
    )

    result = await db.execute(statement)

    record = result.one_or_none()

    if record is None:
        raise authentication_exception()

    user, user_session = record

    # --------------------------------------------------------
    # Step 4: Validate Account Lock Status
    # --------------------------------------------------------

    if user.locked_until is not None and user.locked_until > current_time:
        raise authentication_exception()

    # --------------------------------------------------------
    # Step 5: Return Authenticated Session
    # --------------------------------------------------------

    return AuthenticatedSession(
        user=user,
        session_id=user_session.id,
    )


# ============================================================
# Current User Dependency
# ============================================================


async def get_current_user(
    auth: Annotated[
        AuthenticatedSession,
        Depends(get_authenticated_session),
    ],
) -> User:
    """
    Return the authenticated user.

    Authentication and session validation are delegated to
    get_authenticated_session().

    Existing endpoints using Depends(get_current_user)
    remain compatible.
    """

    return auth.user
