import os
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # Database Configuration
    # Fallback to local asyncpg driver URL
    DATABASE_URL: str = os.getenv("DATABASE_URL", "postgresql+asyncpg://postgres:secret@localhost:5432/quant_db")

    # Global System Settings
    ENVIRONMENT: str = os.getenv("ENVIRONMENT", "development")
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")

    class Config:
        env_file = ".env"


settings = Settings()
