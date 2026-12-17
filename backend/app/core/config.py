"""Core application configuration and environment settings for NIRMAYA."""

from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field, computed_field
from typing import List, Literal, Optional
from datetime import datetime, timezone


DEFAULT_DEV_SECRET_KEY = "nirmaya-super-secret-dev-key-change-in-production-2026"


class Settings(BaseSettings):
    """NIRMAYA platform settings with environment validation."""

    # Project Metadata
    PROJECT_NAME: str = "NIRMAYA"
    PROJECT_FULL_NAME: str = (
        "Networked Interoperable Records Medical Assets & Your Archives"
    )
    VERSION: str = "1.2.0"
    API_V1_STR: str = "/api/v1"

    # Environment & Debugging
    ENVIRONMENT: Literal["development", "staging", "production"] = "development"
    DEBUG: bool = True

    # Security & Tokens
    SECRET_KEY: str = Field(
        default=DEFAULT_DEV_SECRET_KEY,
        description="Core JWT signing secret",
    )
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7 days
    JWT_ALGORITHM: str = Field(
        default="HS256",
        description="JWT signature verification algorithm",
    )
    JWT_AUDIENCE: str = Field(
        default="authenticated",
        description="Expected JWT audience claim for Supabase Auth",
    )

    # CORS Allowed Origins
    BACKEND_CORS_ORIGINS: List[str] = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:8000",
        "http://127.0.0.1:8000",
        "https://nirmaya-tau.vercel.app",
        "https://nirmaya.vercel.app",
    ]

    # Database Configuration (PostgreSQL 16)
    DATABASE_URL: str = Field(
        default="postgresql+asyncpg://postgres:postgres@localhost:5432/nirmaya",
        description="Async PostgreSQL connection string",
    )
    DATABASE_POOL_SIZE: int = 10
    DATABASE_MAX_OVERFLOW: int = 20
    DATABASE_POOL_TIMEOUT: int = 30
    DATABASE_POOL_RECYCLE: int = 3600
    DATABASE_ECHO: bool = False

    # Supabase Auth & Storage
    SUPABASE_URL: str = Field(default="", description="Supabase project endpoint URL")
    SUPABASE_KEY: str = Field(default="", description="Supabase publishable anon key")
    SUPABASE_SERVICE_ROLE_KEY: str = Field(
        default="", description="Supabase service role administrative key"
    )
    STORAGE_BUCKET: str = Field(default="nirmaya-records", description="Private object storage bucket name")
    EMAIL_PROVIDER: Literal["resend", "brevo"] = "resend"
    EMAIL_API_KEY: str = Field(default="", description="Resend or Brevo API key (optional)")
    EMAIL_FROM: str = Field(default="noreply@nirmaya.health", description="Verified sender address")
    FRONTEND_URL: str = Field(default="https://nirmaya-tau.vercel.app", description="Frontend base URL for reset/QR links")
    SENTRY_DSN: str = Field(default="", description="Optional Sentry DSN (send_default_pii=False)")
    SUPABASE_JWT_SECRET: str = Field(
        default="supabase-jwt-secret-placeholder-32-chars-long",
        description="JWT secret for validating Supabase access tokens",
    )

    # Healthcare Interoperability Flags
    FHIR_VERSION: str = "R4"
    ABDM_SANDBOX_ENABLED: bool = True
    ABDM_LIVE_ENABLED: bool = False
    ABDM_GATEWAY_URL: str = Field(
        default="https://dev.abdm.gov.in/gateway",
        description="National Health Authority ABDM Gateway base URL",
    )
    ABDM_CLIENT_ID: str = Field(
        default="SBX_001234",
        description="ABDM Sandbox registered Client ID",
    )
    ABDM_CLIENT_SECRET: str = Field(
        default="sbx-client-secret-placeholder-key-2026",
        description="ABDM Sandbox Client Secret",
    )
    ABDM_CM_ID: str = Field(
        default="sbx",
        description="ABDM Consent Manager Identifier (e.g. sbx)",
    )
    ABDM_REQUEST_TIMEOUT_SECONDS: float = Field(
        default=15.0,
        description="Timeout for ABDM Gateway HTTP calls in seconds",
    )
    ABDM_ENCRYPTION_PUBLIC_KEY: str = Field(
        default="",
        description="Optional PEM-encoded RSA public key for demographic encryption",
    )
    ABDM_ENCRYPTION_PRIVATE_KEY: str = Field(
        default="",
        description="Optional PEM-encoded RSA private key for decryption",
    )

    # DigiLocker OAuth 2.0 & e-Aadhaar Integration
    DIGILOCKER_CLIENT_ID: str = Field(
        default="NIRMAYA_DL_001",
        description="DigiLocker Registered Client ID",
    )
    DIGILOCKER_CLIENT_SECRET: str = Field(
        default="dl-secret-placeholder-key-2026",
        description="DigiLocker Client Secret Key",
    )
    DIGILOCKER_REDIRECT_URI: str = Field(
        default="http://localhost:3000/patient?digilocker=callback",
        description="DigiLocker OAuth2 redirect URI",
    )
    DIGILOCKER_AUTH_URL: str = Field(
        default="https://api.digitallocker.gov.in/public/oauth2/1/authorize",
        description="DigiLocker OAuth2 authorization endpoint",
    )
    DIGILOCKER_TOKEN_URL: str = Field(
        default="https://api.digitallocker.gov.in/public/oauth2/1/token",
        description="DigiLocker OAuth2 token endpoint",
    )
    DIGILOCKER_USER_URL: str = Field(
        default="https://api.digitallocker.gov.in/public/oauth2/1/user",
        description="DigiLocker user profile endpoint",
    )
    DIGILOCKER_EAADHAAR_URL: str = Field(
        default="https://api.digitallocker.gov.in/public/oauth2/1/xml/eaadhaar",
        description="DigiLocker e-Aadhaar XML retrieval endpoint",
    )
    DIGILOCKER_SIMULATION_MODE: bool = Field(
        default=True,
        description="Whether to use simulated DigiLocker sandbox fixtures for offline testing",
    )

    # Rate Limiting & Abuse Defense
    RATE_LIMIT_ENABLED: bool = True
    RATE_LIMIT_AUTH_PER_MINUTE: int = 15
    RATE_LIMIT_API_PER_MINUTE: int = 60
    RATE_LIMIT_BURST_CAPACITY: int = 20
    SECURITY_HSTS_SECONDS: int = 31536000  # 1 year

    # Redis & Distributed WebSockets Configuration
    REDIS_URL: Optional[str] = Field(
        default="redis://localhost:6379/0",
        description="Redis connection URL for distributed Pub/Sub broadcast bus",
    )
    REDIS_ENABLED: bool = Field(
        default=False,
        description="Whether to use real Redis server (True) or in-memory broadcast bus (False)",
    )
    WS_HEARTBEAT_INTERVAL_SECONDS: int = Field(
        default=30,
        description="Heartbeat ping interval for active WebSocket connections",
    )
    WS_HEARTBEAT_TIMEOUT_SECONDS: int = Field(
        default=60,
        description="Timeout seconds before dropping inactive WebSocket connections",
    )
    WS_MAX_MESSAGE_BYTES: int = Field(
        default=65536,
        description="Maximum message payload bytes permitted over WebSockets",
    )
    WS_TOKEN_PARAM: str = Field(
        default="token",
        description="Query parameter name containing client JWT auth token",
    )

    model_config = SettingsConfigDict(
        case_sensitive=True,
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @computed_field
    @property
    def is_production(self) -> bool:
        return self.ENVIRONMENT == "production"

    @computed_field
    @property
    def sync_database_url(self) -> str:
        """Derive synchronous database URL for Alembic and migration tools."""
        url = self.DATABASE_URL
        if url.startswith("postgresql+asyncpg://"):
            return url.replace("postgresql+asyncpg://", "postgresql+psycopg2://", 1)
        if url.startswith("sqlite+aiosqlite://"):
            return url.replace("sqlite+aiosqlite://", "sqlite://", 1)
        return url


settings = Settings()


def validate_runtime_security(cfg: Settings = settings) -> None:
    """Refuse unsafe startup configurations in staging/production."""
    if cfg.ENVIRONMENT not in {"staging", "production"}:
        return
    if cfg.SECRET_KEY == DEFAULT_DEV_SECRET_KEY or len(cfg.SECRET_KEY) < 32:
        raise RuntimeError(
            "Unsafe SECRET_KEY for staging/production: set a random secret of at least 32 characters."
        )
    if cfg.DEBUG:
        raise RuntimeError("DEBUG must be False in staging/production environments.")
