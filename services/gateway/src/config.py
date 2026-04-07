from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    AUTH_SERVICE_URL: str = "http://localhost:8001"
    USER_SERVICE_URL: str = "http://localhost:8002"
    COMMUNITY_SERVICE_URL: str = "http://localhost:8003"
    CONTENT_SERVICE_URL: str = "http://localhost:8004"
    PLATFORM_SERVICE_URL: str = "http://localhost:8005"
    GATEWAY_PORT: int = 8000
    SECRET_KEY: str = ""
    ALGORITHM: str = "HS256"
    REDIS_URL: str = "redis://localhost:6379"

    model_config = SettingsConfigDict(env_file=".env")


settings = Settings()
