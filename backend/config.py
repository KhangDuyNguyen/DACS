"""
PoseFit — Configuration (Giai đoạn 2: pydantic-settings).

Đọc env vars qua pydantic BaseSettings → có type validation + default rõ ràng.
Backward-compat: giữ module-level constants (`JWT_SECRET`, `ENV`, `CORS_ORIGINS`...)
để code cũ `from .. import config; config.JWT_SECRET` không break.

Env quan trọng:
    POSEFIT_ENV               dev|test|production   (default: dev)
    POSEFIT_JWT_SECRET        bắt buộc khi ENV=production
    POSEFIT_CORS_ORIGINS      CSV danh sách origin
    POSEFIT_TEST_MODE         1 → SQLite in-memory (test only)
    POSEFIT_SMTP_HOST/USER/PASS  SMTP cho gửi OTP (production)
    POSEFIT_OTP_TTL_MINUTES   default 15
    POSEFIT_LEGACY_FORGOT     1 → giữ endpoint /forgot-password 1-step
    POSEFIT_LOG_LEVEL         DEBUG|INFO|WARN|ERROR
"""
from __future__ import annotations

import os
import sys
from typing import Literal

try:
    # pydantic-settings ≥ 2.x (cho pydantic 2.7+)
    from pydantic_settings import BaseSettings, SettingsConfigDict
    _PYDANTIC_SETTINGS_AVAILABLE = True
except ImportError:
    # Fallback nếu chưa cài pydantic-settings — tạm dùng pydantic.BaseSettings cũ
    _PYDANTIC_SETTINGS_AVAILABLE = False
    from pydantic import BaseModel as BaseSettings  # type: ignore[assignment]
    SettingsConfigDict = dict  # type: ignore[assignment, misc]


# ============================================================================
# Settings model
# ============================================================================
class _Settings(BaseSettings):
    if _PYDANTIC_SETTINGS_AVAILABLE:
        model_config = SettingsConfigDict(
            env_prefix="POSEFIT_",
            env_file=".env",
            env_file_encoding="utf-8",
            extra="ignore",  # ignore env vars không biết
            case_sensitive=False,
        )

    # ----- Environment -------------------------------------------------------
    env: Literal["dev", "development", "test", "production"] = "dev"
    test_mode: bool = False
    log_level: str = "INFO"

    # ----- Database (SQL Server) --------------------------------------------
    db_driver: str = "ODBC Driver 17 for SQL Server"
    db_server: str = "localhost\\SQLEXPRESS"
    db_name: str = "PoseFit"
    db_trusted: str = "yes"
    db_user: str = ""
    db_pass: str = ""

    # ----- JWT --------------------------------------------------------------
    jwt_secret: str = ""
    jwt_expire_hours: int = 24

    # ----- CORS — CSV list, parse trong validator --------------------------
    cors_origins: str = (
        "http://localhost:5500,http://127.0.0.1:5500,"
        "http://localhost:3000,http://127.0.0.1:3000,"
        "http://localhost:8000,http://127.0.0.1:8000,"
        "null"
    )

    # ----- OTP / Email -------------------------------------------------------
    otp_ttl_minutes: int = 15
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_pass: str = ""
    smtp_from: str = "PoseFit <noreply@posefit.local>"
    email_mode: str = ""   # auto-derived nếu empty

    # ----- Stream token ------------------------------------------------------
    stream_token_ttl: int = 300

    # ----- Rate limit --------------------------------------------------------
    rate_limit: str = ""   # "1"/"0" string vì giữ tương thích cũ
    redis_url: str = ""

    # ----- Compat ------------------------------------------------------------
    legacy_forgot: bool = False


_settings = _Settings()


# ============================================================================
# Derived values + fail-fast validation
# ============================================================================
ENV: str = _settings.env.lower()
IS_PRODUCTION: bool = ENV == "production"
IS_DEV: bool = ENV in ("dev", "development")
TEST_MODE: bool = _settings.test_mode or os.getenv("POSEFIT_TEST_MODE", "0") == "1"
IS_TEST: bool = ENV == "test" or TEST_MODE

LOG_LEVEL: str = _settings.log_level.upper()

# ----- Database connection string -------------------------------------------
DB_DRIVER  = _settings.db_driver
DB_SERVER  = _settings.db_server
DB_NAME    = _settings.db_name
DB_TRUSTED = _settings.db_trusted
DB_USER    = _settings.db_user
DB_PASS    = _settings.db_pass

if DB_TRUSTED.lower() == "yes":
    CONN_STR = (
        f"DRIVER={{{DB_DRIVER}}};"
        f"SERVER={DB_SERVER};DATABASE={DB_NAME};"
        f"Trusted_Connection=yes;TrustServerCertificate=yes;"
    )
else:
    CONN_STR = (
        f"DRIVER={{{DB_DRIVER}}};"
        f"SERVER={DB_SERVER};DATABASE={DB_NAME};"
        f"UID={DB_USER};PWD={DB_PASS};TrustServerCertificate=yes;"
    )

# ----- JWT — fail-fast cho production ---------------------------------------
_DEFAULT_DEV_SECRET = "posefit-dev-secret-change-me-in-production"
JWT_SECRET: str = _settings.jwt_secret.strip()

if not JWT_SECRET:
    if IS_PRODUCTION:
        sys.stderr.write(
            "[FATAL] POSEFIT_JWT_SECRET chưa được set khi POSEFIT_ENV=production.\n"
            "        Tạo secret mạnh:\n"
            "          python -c \"import secrets; print(secrets.token_urlsafe(48))\"\n"
            "        rồi set env trước khi start server.\n"
        )
        raise RuntimeError("POSEFIT_JWT_SECRET is required in production environment")
    JWT_SECRET = _DEFAULT_DEV_SECRET

if IS_PRODUCTION and len(JWT_SECRET) < 32:
    raise RuntimeError(
        f"POSEFIT_JWT_SECRET quá ngắn (>= 32 chars required in prod, got {len(JWT_SECRET)})"
    )

JWT_ALGORITHM: str    = "HS256"
JWT_EXPIRE_HOURS: int = _settings.jwt_expire_hours

# ----- CORS — parse CSV ------------------------------------------------------
CORS_ORIGINS: list[str] = [
    o.strip() for o in _settings.cors_origins.split(",") if o.strip()
]

# ----- OTP / Email -----------------------------------------------------------
OTP_TTL_MINUTES: int = _settings.otp_ttl_minutes
SMTP_HOST: str = _settings.smtp_host
SMTP_PORT: int = _settings.smtp_port
SMTP_USER: str = _settings.smtp_user
SMTP_PASS: str = _settings.smtp_pass
SMTP_FROM: str = _settings.smtp_from

# Auto-derive email mode khi user không tự set
if _settings.email_mode:
    EMAIL_MODE: str = _settings.email_mode.lower()
else:
    EMAIL_MODE = "smtp" if (IS_PRODUCTION and SMTP_HOST) else "console"

# ----- Stream token + Rate limit + Compat -----------------------------------
STREAM_TOKEN_TTL_SECONDS: int = _settings.stream_token_ttl

if _settings.rate_limit == "":
    RATE_LIMIT_ENABLED: bool = not IS_TEST
else:
    RATE_LIMIT_ENABLED = _settings.rate_limit == "1"

LEGACY_FORGOT_ENDPOINT: bool = _settings.legacy_forgot


# ============================================================================
# Public accessor để service code dùng
# ============================================================================
def get_settings() -> _Settings:
    """Trả raw Settings object (cho code muốn truy cập dynamic)."""
    return _settings
