from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import field_validator
import json


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", case_sensitive=True)

    # Database
    DATABASE_URL: str

    # API
    API_V1_PREFIX: str = "/api/v1"
    PROJECT_NAME: str = "RescueSync"
    BACKEND_CORS_ORIGINS: List[str] = []

    # Security
    SECRET_KEY: str
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # Pawlytics
    PAWLYTICS_API_URL: str
    PAWLYTICS_USERNAME: str
    PAWLYTICS_PASSWORD: str
    PAWLYTICS_ORGANIZATION_ID: str = ""
    PAWLYTICS_SYNC_INTERVAL_MINUTES: int = 15
    PAWLYTICS_APPLICATION_TYPES: str = "FOSTER,ADOPTION"  # Comma-separated
    PAWLYTICS_AUTH0_DOMAIN: str = ""
    PAWLYTICS_CLIENT_ID: str = ""
    PAWLYTICS_AUDIENCE: str = ""

    # Email
    SMTP_HOST: str
    SMTP_PORT: int = 587
    SMTP_USER: str
    SMTP_PASSWORD: str
    SMTP_FROM_EMAIL: str
    SMTP_FROM_NAME: str = "RescueSync"

    # Application
    ENVIRONMENT: str = "development"
    FRONTEND_URL: str = "http://localhost:5173"

    @field_validator("BACKEND_CORS_ORIGINS", mode="before")
    @classmethod
    def assemble_cors_origins(cls, v: str | List[str]) -> List[str]:
        if isinstance(v, str):
            return json.loads(v)
        return v


settings = Settings()
