"""Application configuration."""

from pydantic_settings import BaseSettings
from typing import List


class Settings(BaseSettings):
    """Application settings."""

    # App
    app_env: str = "development"
    app_debug: bool = True
    app_port: int = 8001

    # Database
    database_url: str = "postgresql+asyncpg://agentcare:password@localhost:5432/agentcare_pub"

    # Redis
    redis_url: str = "redis://localhost:6379/1"

    # LLM Providers
    openai_api_key: str = ""
    anthropic_api_key: str = ""

    # Default LLM
    default_llm_provider: str = "openai"
    default_llm_model: str = "gpt-4-turbo-preview"

    # Email
    smtp_host: str = "smtp.gmail.com"
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_from_name: str = "AgentCare"
    smtp_from_email: str = "noreply@agentcare.com"

    # Frontend URL
    frontend_url: str = "http://localhost:3003"

    # Admin Alert Email (for failure notifications)
    admin_alert_email: str = "raja.rahamath@gmail.com"

    # JWT
    jwt_secret: str = "your-super-secret-jwt-key-change-in-production"
    jwt_algorithm: str = "HS256"
    jwt_expiry_hours: int = 24

    # Logging
    log_level: str = "DEBUG"

    # CORS
    cors_origins: str = "http://localhost:3000,http://localhost:3003"

    # Knowledge Base
    knowledge_base_path: str = "./data/knowledge_base"

    @property
    def cors_origins_list(self) -> List[str]:
        return [origin.strip() for origin in self.cors_origins.split(",")]

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()
