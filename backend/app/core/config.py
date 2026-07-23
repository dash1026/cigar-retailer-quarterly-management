from functools import lru_cache
from pathlib import Path

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_env: str = Field("development", alias="APP_ENV")
    app_name: str = Field("雪茄零售户季度分档数据管理系统", alias="APP_NAME")
    app_secret_key: str = Field("dev-only-change-me", alias="APP_SECRET_KEY")
    tz: str = Field("Asia/Shanghai", alias="TZ")
    database_url: str = Field(
        "postgresql+psycopg://cigar_app:password@postgres:5432/cigar_management",
        alias="DATABASE_URL",
    )
    cors_origins: str = Field("http://localhost:5173", alias="CORS_ORIGINS")
    allowed_hosts: str = Field("localhost,127.0.0.1", alias="ALLOWED_HOSTS")
    session_cookie_name: str = Field("cigar_session", alias="SESSION_COOKIE_NAME")
    session_max_age_seconds: int = Field(1800, alias="SESSION_MAX_AGE_SECONDS")
    session_secure: bool = Field(False, alias="SESSION_SECURE")
    max_upload_size_mb: int = Field(20, alias="MAX_UPLOAD_SIZE_MB")
    max_excel_rows: int = Field(100000, alias="MAX_EXCEL_ROWS")
    max_excel_cells: int = Field(3000000, alias="MAX_EXCEL_CELLS")
    max_excel_sheets: int = Field(10, alias="MAX_EXCEL_SHEETS")
    upload_root: Path = Field(Path("/data/uploads"), alias="UPLOAD_ROOT")
    export_root: Path = Field(Path("/data/exports"), alias="EXPORT_ROOT")
    temp_root: Path = Field(Path("/data/temp"), alias="TEMP_ROOT")
    backup_root: Path = Field(Path("/data/backups"), alias="BACKUP_ROOT")
    scoring_rule_version: str = Field("1.0.0", alias="SCORING_RULE_VERSION")
    business_score_weight: str = Field("0.60", alias="BUSINESS_SCORE_WEIGHT")
    integrity_score_a: str = Field("10", alias="INTEGRITY_SCORE_A")
    log_level: str = Field("INFO", alias="LOG_LEVEL")
    admin_username: str = Field("admin", alias="ADMIN_USERNAME")
    admin_initial_password: str | None = Field(None, alias="ADMIN_INITIAL_PASSWORD")
    test_database_url: str | None = Field(None, alias="TEST_DATABASE_URL")

    @field_validator("app_secret_key")
    @classmethod
    def reject_default_secret(cls, value: str, info):
        env = info.data.get("app_env")
        if env == "production" and value in {
            "dev-only-change-me",
            "replace-with-a-long-random-secret",
        }:
            raise ValueError("production APP_SECRET_KEY must be changed")
        return value

    @property
    def cors_origin_list(self) -> list[str]:
        return [x.strip() for x in self.cors_origins.split(",") if x.strip()]

    @property
    def allowed_host_list(self) -> list[str]:
        return [x.strip() for x in self.allowed_hosts.split(",") if x.strip()]

    def model_post_init(self, __context: object) -> None:
        if self.app_env == "production" and "*" in self.cors_origin_list:
            raise ValueError(
                "production CORS_ORIGINS cannot contain '*' when credentials are enabled"
            )


@lru_cache
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]
