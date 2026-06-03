"""
Alembic env — đọc connection từ POSEFIT config (SQL Server prod).

Test mode (SQLite in-memory) KHÔNG dùng Alembic — schema được init thẳng
từ `backend/db/conn.py::_init_sqlite_schema`. Mỗi lần test rebuild from scratch.
"""
from __future__ import annotations

import os
import sys
from logging.config import fileConfig

from alembic import context

# Cho phép import backend.* từ Alembic
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Thiết lập POSEFIT_TEST_MODE=0 để Alembic luôn chạy production path
os.environ.setdefault("POSEFIT_TEST_MODE", "0")
os.environ.setdefault("POSEFIT_ENV", os.environ.get("POSEFIT_ENV", "dev"))

config = context.config

# Setup loggers theo alembic.ini
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# ---------------------------------------------------------------------------
# Build SQLAlchemy URL từ POSEFIT_DB_* env (cùng format như backend.config)
# ---------------------------------------------------------------------------
from backend import config as posefit_config  # noqa: E402

_DB_DRIVER  = posefit_config.DB_DRIVER.replace(" ", "+")
_DB_SERVER  = posefit_config.DB_SERVER
_DB_NAME    = posefit_config.DB_NAME
_DB_TRUSTED = posefit_config.DB_TRUSTED.lower() == "yes"

if _DB_TRUSTED:
    sqla_url = (
        f"mssql+pyodbc://@{_DB_SERVER}/{_DB_NAME}"
        f"?driver={_DB_DRIVER}&trusted_connection=yes&TrustServerCertificate=yes"
    )
else:
    sqla_url = (
        f"mssql+pyodbc://{posefit_config.DB_USER}:{posefit_config.DB_PASS}"
        f"@{_DB_SERVER}/{_DB_NAME}"
        f"?driver={_DB_DRIVER}&TrustServerCertificate=yes"
    )

config.set_main_option("sqlalchemy.url", sqla_url)


# ---------------------------------------------------------------------------
# KHÔNG dùng metadata autogenerate — toàn bộ migration viết tay với op.execute().
# Lý do: project không dùng SQLAlchemy ORM, schema track qua raw SQL.
# ---------------------------------------------------------------------------
target_metadata = None


def run_migrations_offline() -> None:
    """Sinh SQL dump không cần connect DB."""
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url, target_metadata=target_metadata,
        literal_binds=True, dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Connect DB thật và áp migration."""
    from sqlalchemy import engine_from_config, pool

    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.", poolclass=pool.NullPool,
    )
    with connectable.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
