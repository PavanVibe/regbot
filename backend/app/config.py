from typing import Literal

from pydantic import SecretStr, field_validator
from pydantic_settings import BaseSettings
from sqlalchemy import URL, make_url


class Settings(BaseSettings):
    database_url: SecretStr | None = None
    postgres_user: str = "regbot"
    postgres_password: str = ""
    postgres_db: str = "regbot"
    postgres_host: str = "localhost"
    postgres_port: int = 5433

    llm_provider: Literal["anthropic", "google"] | None = None
    anthropic_api_key: SecretStr | None = None
    anthropic_model: str = "claude-opus-5-5"
    google_api_key: SecretStr | None = None
    google_model: str = "gemini-3.5-flash-lite"

    min_score: float = 0.3
    daily_question_limit: int = 100

    @field_validator(
        "database_url", "llm_provider", "anthropic_api_key", "google_api_key", mode="before"
    )
    @classmethod
    def blank_means_unset(cls, value: str | None) -> str | None:
        return value.strip() or None if isinstance(value, str) else value

    @property
    def sqlalchemy_url(self) -> URL:
        if self.database_url:
            url = make_url(self.database_url.get_secret_value())
            return url.set(drivername="postgresql+psycopg")
        return URL.create(
            "postgresql+psycopg",
            username=self.postgres_user,
            password=self.postgres_password,
            host=self.postgres_host,
            port=self.postgres_port,
            database=self.postgres_db,
        )


settings = Settings()
