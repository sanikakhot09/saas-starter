
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import URL


class Settings(BaseSettings):
    app_name: str = "SaaS Starter"
    environment: str = "development"

    # PostgreSQL Database Configuration
    db_host: str = "localhost"
    db_port: int = 5432
    db_name: str = "saas_starter"
    db_user: str = "postgres"
    db_password: str = ""

    @property
    def database_url(self) -> URL:
        return URL.create(
            drivername="postgresql+asyncpg",
            username=self.db_user,
            password=self.db_password,
            host=self.db_host,
            port=self.db_port,
            database=self.db_name,
        )

    # Security
    secret_key: str = "change-this-development-secret-before-deploying"
    access_token_minutes: int = 15
    refresh_token_days: int = 30

    # Frontend
    frontend_origin: str = "http://localhost:3000"
    secure_cookies: bool = False

    # Admin Seeding
    seed_admin_email: str = "admin@example.com"
    seed_admin_password: str = ""
    seed_sample_password: str = ""
    seed_admin_name: str = "System Administrator"

    # Password Reset & Email Verification
    reset_link_base_url: str = "http://localhost:3000/auth/reset-password"
    verification_link_base_url: str = "http://localhost:3000/auth/verify-email"

    # SMTP Configuration
    smtp_host: str | None = None
    smtp_port: int = 587
    smtp_username: str | None = None
    smtp_password: str | None = None
    smtp_from_email: str = "no-reply@example.com"
    smtp_starttls: bool = True

    # File Upload
    upload_dir: str = "uploads"
    max_upload_bytes: int = 5 * 1024 * 1024

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
