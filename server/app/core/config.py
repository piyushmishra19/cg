from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

_SERVER_ROOT = Path(__file__).resolve().parents[2]
_REPO_ROOT = Path(__file__).resolve().parents[3]

WEAK_JWT_SECRETS = {
    "",
    "change-this-to-a-secure-random-string-in-production",
    "secret",
    "changeme",
    "jwt-secret",
}

DEV_CORS_ORIGINS = (
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:4173",
    "http://127.0.0.1:4173",
    "http://localhost:8080",
    "http://127.0.0.1:8080",
)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(_REPO_ROOT / ".env", _SERVER_ROOT / ".env", ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    DATABASE_URL: str = "postgresql://postgres:postgres@localhost:5432/caregate"
    JWT_SECRET: str = "change-this-to-a-secure-random-string-in-production"
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRATION_MINUTES: int = 60 * 24 * 7  # 7 days
    CLIENT_URL: str = "https://cg-rz7z.onrender.com"
    CORS_ORIGINS: str = ""
    APP_NAME: str = "CareGate API"
    DEBUG: bool = True
    ENVIRONMENT: str = "development"
    QR_EXPIRATION_HOURS: int = 72
    UPLOAD_DIR: str = "./uploads"
    MAX_FILE_SIZE_MB: int = 10

    AI_PROVIDER: str = "mock"
    AI_MODEL: str = "mock-caregate-v1"
    AI_API_KEY: str = ""
    AI_API_BASE_URL: str = "https://api.openai.com/v1"
    AI_EMBEDDING_PROVIDER: str = "deterministic"
    AI_EMBEDDING_MODEL: str = "caregate-hash-v1"
    AI_EMBEDDING_DIM: int = 64
    AI_CHUNK_SIZE: int = 500
    AI_CHUNK_OVERLAP: int = 80
    AI_MAX_CHUNKS: int = 6
    AI_REQUEST_TIMEOUT_SECONDS: float = Field(default=45.0)

    @property
    def is_production(self) -> bool:
        return self.ENVIRONMENT.strip().lower() == "production"

    def fastapi_debug(self) -> bool:
        return bool(self.DEBUG) and not self.is_production

    def cors_origin_list(self) -> list[str]:
        origins: list[str] = []
        if self.CLIENT_URL.strip():
            origins.append(self.CLIENT_URL.strip().rstrip("/"))
        for raw in self.CORS_ORIGINS.split(","):
            value = raw.strip().rstrip("/")
            if value and value != "*":
                origins.append(value)
        if not self.is_production:
            origins.extend(DEV_CORS_ORIGINS)
        unique: list[str] = []
        for origin in origins:
            if origin not in unique:
                unique.append(origin)
        return unique


def assert_settings_safe(settings: Settings) -> None:
    """Fail closed in production when required secrets are missing or weak."""
    if not settings.is_production:
        return
    secret = (settings.JWT_SECRET or "").strip()
    if secret in WEAK_JWT_SECRETS or len(secret) < 32:
        raise RuntimeError(
            "JWT_SECRET must be set to a strong value of at least 32 characters when ENVIRONMENT=production."
        )
    if not settings.DATABASE_URL.strip():
        raise RuntimeError("DATABASE_URL is required when ENVIRONMENT=production.")
    if not settings.cors_origin_list():
        raise RuntimeError(
            "Set CLIENT_URL or CORS_ORIGINS to an explicit origin when ENVIRONMENT=production. Wildcard CORS is not allowed."
        )


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    assert_settings_safe(settings)
    return settings
