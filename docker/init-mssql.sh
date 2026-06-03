#!/usr/bin/env bash
# =============================================================================
# Init script — chạy 1 lần sau khi `docker compose up` lần đầu.
# Apply schema.sql + seed.sql vào SQL Server container.
# =============================================================================
set -euo pipefail

if [[ -z "${MSSQL_SA_PASSWORD:-}" ]]; then
    echo "[init-mssql] ERROR: MSSQL_SA_PASSWORD env var không được set" >&2
    exit 1
fi

echo "[init-mssql] Waiting for SQL Server to be ready..."
for i in {1..30}; do
    if docker compose exec -T mssql /opt/mssql-tools18/bin/sqlcmd \
        -S localhost -U sa -P "$MSSQL_SA_PASSWORD" -No -Q "SELECT 1" >/dev/null 2>&1; then
        break
    fi
    sleep 2
done

echo "[init-mssql] Creating database PoseFit..."
docker compose exec -T mssql /opt/mssql-tools18/bin/sqlcmd \
    -S localhost -U sa -P "$MSSQL_SA_PASSWORD" -No \
    -Q "IF NOT EXISTS (SELECT * FROM sys.databases WHERE name='PoseFit')
        CREATE DATABASE PoseFit COLLATE Vietnamese_CI_AS"

echo "[init-mssql] Applying schema.sql..."
docker compose exec -T mssql /opt/mssql-tools18/bin/sqlcmd \
    -S localhost -U sa -P "$MSSQL_SA_PASSWORD" -No \
    -d PoseFit -i /docker-entrypoint/schema.sql

echo "[init-mssql] Applying seed.sql..."
docker compose exec -T mssql /opt/mssql-tools18/bin/sqlcmd \
    -S localhost -U sa -P "$MSSQL_SA_PASSWORD" -No \
    -d PoseFit -i /docker-entrypoint/seed.sql

echo "[init-mssql] Done. Restart backend để pickup schema mới:"
echo "             docker compose restart backend"
