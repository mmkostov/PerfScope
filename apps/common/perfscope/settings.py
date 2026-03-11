from __future__ import annotations

from functools import lru_cache

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_name: str = "PerfScope"
    app_env: str = "development"
    log_level: str = "INFO"

    database_url: str = "postgresql+psycopg://perfscope:perfscope@postgres:5432/perfscope"
    redis_url: str = "redis://redis:6379/0"
    queue_name: str = "website_checks"

    cors_origins: list[str] | str = Field(default_factory=lambda: ["http://localhost:3000", "http://localhost"])

    rate_limit_per_minute: int = 30
    request_timeout_seconds: float = 20.0
    max_redirects: int = 5
    allow_private_targets: bool = False
    user_agent: str = "PerfScope/1.0 (+https://perfscope.local)"
    enable_tls_probe: bool = True

    worker_metrics_port: int = 9101
    worker_queue_depth_poll_seconds: int = 5

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, value: object) -> list[str]:
        if isinstance(value, list):
            return [str(item).strip() for item in value if str(item).strip()]
        if isinstance(value, str):
            if value.strip().startswith("["):
                stripped = value.strip().strip("[]")
                if not stripped:
                    return []
                return [v.strip().strip('"').strip("'") for v in stripped.split(",") if v.strip()]
            return [v.strip() for v in value.split(",") if v.strip()]
        return ["http://localhost:3000", "http://localhost"]


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
