from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    database_url: str
    jwt_secret_key: str
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60
    public_base_url: str = "http://localhost:8000"
    app_env: str = "development"
    log_level: str = "INFO"
    cors_origins: list[str] = ["http://localhost:8000", "http://127.0.0.1:8000"]
    trusted_hosts: list[str] = [
        "testserver",
        "localhost",
        "127.0.0.1",
        "[::1]",
    ]
    rate_limit_enabled: bool = True

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"


settings = Settings()
