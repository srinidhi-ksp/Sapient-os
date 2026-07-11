"""
Sapient OS — Configuration
Loads all environment variables from .env file.
Uses Pydantic v2 BaseSettings.
"""

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # Supabase connection
    SUPABASE_URL: str
    SUPABASE_KEY: str
    SUPABASE_JWT_SECRET: str

    # Application
    APP_NAME: str = "Sapient OS"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False

    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
        "extra": "ignore"
    }


settings = Settings()