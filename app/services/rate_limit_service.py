import hashlib
import hmac
import secrets

from fastapi import HTTPException, status
from redis.asyncio import Redis
from redis.exceptions import RedisError

from app.core.config import settings


class RateLimitService:

    def __init__(self, redis: Redis):
        self.redis = redis

    @staticmethod
    def _hash_identifier(value: str) -> str:
        return hashlib.sha256(value.encode("utf-8")).hexdigest()

    async def _check_limit(
        self,
        key: str,
        limit: int,
        window_seconds: int,
        detail: str,
    ) -> None:

        # Lua script ensures increment and expiration are atomic.
        script = """
        local current = redis.call('INCR', KEYS[1])

        if current == 1 then
            redis.call('EXPIRE', KEYS[1], ARGV[1])
        end

        return current
        """

        try:
            current = await self.redis.eval(
                script,
                1,
                key,
                window_seconds,
            )

        except RedisError:
            # Fail closed for authentication endpoints.
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Authentication temporarily unavailable",
            )

        if current > limit:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=detail,
                headers={"Retry-After": str(window_seconds)},
            )

    async def check_login_limits(
        self,
        ip_address: str,
        email: str,
    ) -> None:

        ip_key = "iam:login:ip:" + self._hash_identifier(ip_address)

        email_key = "iam:login:email:" + self._hash_identifier(email.lower())

        detail = "Too many login attempts. Try again later."

        await self._check_limit(
            ip_key,
            settings.LOGIN_IP_RATE_LIMIT,
            settings.LOGIN_RATE_WINDOW_SECONDS,
            detail,
        )

        await self._check_limit(
            email_key,
            settings.LOGIN_EMAIL_RATE_LIMIT,
            settings.LOGIN_RATE_WINDOW_SECONDS,
            detail,
        )

    async def check_forgot_password_limits(
        self,
        ip_address: str,
        email: str,
    ) -> None:

        ip_key = "iam:forgot-password:ip:" + self._hash_identifier(ip_address)

        email_key = "iam:forgot-password:email:" + self._hash_identifier(email.lower())

        detail = "Too many password reset requests. Try again later."

        await self._check_limit(
            ip_key,
            settings.PASSWORD_RESET_IP_RATE_LIMIT,
            settings.PASSWORD_RESET_RATE_WINDOW_SECONDS,
            detail,
        )

        await self._check_limit(
            email_key,
            settings.PASSWORD_RESET_EMAIL_RATE_LIMIT,
            settings.PASSWORD_RESET_RATE_WINDOW_SECONDS,
            detail,
        )
