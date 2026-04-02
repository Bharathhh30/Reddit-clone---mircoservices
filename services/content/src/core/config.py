from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    DATABASE_URL: str
    SECRET_KEY: str
    ALGORITHM: str = "HS256"
    RABBITMQ_URL: str
    REDIS_URL: str
    COMMUNITY_SERVICE_URL: str = "http://localhost:8003"

    model_config = SettingsConfigDict(env_file=".env")


settings = Settings()
