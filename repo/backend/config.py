from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    OPENAI_API_KEY: str = ""
    PYANNOTE_AUTH_TOKEN: str = ""
    SMTP_HOST: str = ""
    SMTP_PORT: int = 587
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_FROM: str = ""
    WHISPER_MODEL: str = "base"
    MAX_UPLOAD_SIZE: int = 500 * 1024 * 1024

    class Config:
        env_file = ".env"


settings = Settings()
