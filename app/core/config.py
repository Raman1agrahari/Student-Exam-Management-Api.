from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    APP_NAME: str = "Student & Exam Management API"
    SQLITE_DB_PATH: str = "exam_system.db"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


BASE_DIR = Path(__file__).resolve().parent.parent.parent
settings = Settings()