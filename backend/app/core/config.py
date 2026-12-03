from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


PROJECT_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    APP_NAME: str = "Biblioteca Virtual API"
    API_PREFIX: str = "/api"
    DB_PATH: str = "biblioteca.db"

    # JWT_SECRET no tiene default: si falta en .env la app no arranca.
    JWT_SECRET: str
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_MINUTES: int = 60

    # Lista separada por comas; vacío = ningún origen permitido (fail-safe).
    CORS_ORIGINS: str = ""

    RATE_LIMIT_PER_MINUTE: int = 30

    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]

    @property
    def rate_limit(self) -> str:
        return f"{self.RATE_LIMIT_PER_MINUTE}/minute"


settings = Settings()

if len(settings.JWT_SECRET.encode("utf-8")) < 32:
    raise RuntimeError("JWT_SECRET debe tener al menos 32 bytes.")
