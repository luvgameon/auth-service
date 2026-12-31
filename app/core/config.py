from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):

    APP_NAME: str = "Enterprise IAM Service"
    APP_ENV: str = "development"

    DATABASE_URL: str

    JWT_ALGORITHM: str = "RS256"
    JWT_ISSUER: str = "enterprise-iam-service"
    JWT_AUDIENCE: str = "enterprise-iam-api"

    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    JWT_REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    JWT_PRIVATE_KEY_PATH: str = "keys/private.pem"
    JWT_PUBLIC_KEY_PATH: str = "keys/public.pem"

    HEALTH_CHECK_SCHEDULER_ENABLED: bool = True
    HEALTH_DB_URL: str = "http://127.0.0.1:8000/health/db"
    HEALTH_CHECK_INTERVAL_MINUTES: float = Field(default=10.0, gt=0)
    HEALTH_CHECK_TIMEOUT_SECONDS: float = Field(default=10.0, gt=0)

    # redis configuration
    REDIS_URL: str = (
        "redis://default:ixOvWURKeD4XXd60KL8vJJFicAONRMpx@redis-11391.c56.east-us.azure.cloud.redislabs.com:11391"
    )

    # login security configuration
    MAX_FAILED_LOGIN_ATTEMPTS: int = 5
    ACCOUNT_LOCK_MINUTES: int = 15

    LOGIN_IP_RATE_LIMIT: int = 10
    LOGIN_EMAIL_RATE_LIMIT: int = 5
    LOGIN_RATE_WINDOW_SECONDS: int = 60

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
