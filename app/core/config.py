from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    # Oracle DB
    DB_HOST: str
    DB_PORT: int = 1521
    DB_SERVICE: str       # e.g. PRAN
    DB_USER: str          # e.g. sos
    DB_PASSWORD: str      # e.g. sos
    DB_TYPE: str = "oracle"

    @property
    def ORACLE_DSN(self) -> str:
        return f"{self.DB_HOST}:{self.DB_PORT}/{self.DB_SERVICE}"

    # JWT
    SECRET_KEY: str = "change_me_in_production_use_32_chars_minimum"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 10080  # 7 days

    # App
    APP_ENV: str = "development"
    FRONTEND_URL: str = "http://localhost:3000"

    class Config:
        env_file = ".env"
        case_sensitive = True


@lru_cache()
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]
