from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    project_name: str = "AI Code Review Platform"
    log_level: str = "INFO"

    database_url: str = "postgresql+psycopg://ai_reviewer:ai_reviewer_password@postgres:5432/ai_code_review"
    redis_url: str = "redis://redis:6379/0"

    backend_host: str = "0.0.0.0"
    backend_port: int = 8000

    github_api_url: str = "https://api.github.com"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")


settings = Settings()
