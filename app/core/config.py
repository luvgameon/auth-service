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

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
