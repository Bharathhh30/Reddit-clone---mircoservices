

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    DATABASE_URL: str
    SECRET_KEY: str
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 30
    SMTP_HOST: str
    SMTP_PORT: int=587
    SMTP_USER: str
    SMTP_PASSWORD: str
    RABBITMQ_URL: str
    REDIS_URL: str

    class Config:
        env_file = ".env"


settings = Settings()
