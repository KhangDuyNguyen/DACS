# =============================================================================
# PoseFit Backend — Multi-stage Dockerfile (Giai đoạn 6)
#
# Stage 1 (builder): cài Python deps + Microsoft ODBC driver
# Stage 2 (runtime): minimal image, non-root user, copy chỉ artifacts cần
#
# Build:   docker build -t posefit:latest .
# Run:     docker run -p 8000:8000 -e POSEFIT_ENV=dev -e POSEFIT_TEST_MODE=1 posefit:latest
# Health:  http://localhost:8000/api/health
# =============================================================================

# -----------------------------------------------------------------------------
# Stage 1: builder
# -----------------------------------------------------------------------------
FROM python:3.11-slim AS builder

ENV PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PYTHONDONTWRITEBYTECODE=1

# System deps: compilers (cho mediapipe wheel build fallback), ODBC headers, curl
RUN apt-get update && apt-get install -y --no-install-recommends \
        gcc g++ curl gnupg2 ca-certificates \
        unixodbc-dev libgl1 libglib2.0-0 && \
    # Microsoft ODBC Driver 18 cho SQL Server
    curl -fsSL https://packages.microsoft.com/keys/microsoft.asc | \
        gpg --dearmor -o /usr/share/keyrings/microsoft.gpg && \
    echo "deb [signed-by=/usr/share/keyrings/microsoft.gpg] https://packages.microsoft.com/debian/12/prod bookworm main" \
        > /etc/apt/sources.list.d/mssql.list && \
    apt-get update && \
    ACCEPT_EULA=Y apt-get install -y --no-install-recommends msodbcsql18 && \
    rm -rf /var/lib/apt/lists/*

WORKDIR /build

# Install Python deps vào --user để dễ copy
COPY backend/requirements.txt .
RUN pip install --user --no-cache-dir -r requirements.txt

# -----------------------------------------------------------------------------
# Stage 2: runtime
# -----------------------------------------------------------------------------
FROM python:3.11-slim AS runtime

# Runtime libs cần cho OpenCV, MediaPipe, ODBC
RUN apt-get update && apt-get install -y --no-install-recommends \
        libgl1 libglib2.0-0 libodbc2 curl ca-certificates && \
    rm -rf /var/lib/apt/lists/* && \
    # Non-root user
    useradd --create-home --shell /bin/bash --uid 1000 posefit

# Copy ODBC driver từ builder
COPY --from=builder /opt/microsoft /opt/microsoft
COPY --from=builder /etc/odbcinst.ini /etc/odbcinst.ini

WORKDIR /app

# Copy Python user-installed packages
COPY --from=builder /root/.local /home/posefit/.local

# Copy app code (chown trực tiếp để khỏi chown sau)
COPY --chown=posefit:posefit backend ./backend
COPY --chown=posefit:posefit alembic ./alembic
COPY --chown=posefit:posefit alembic.ini ./

# Models directory cho MediaPipe (auto-download lần đầu run)
RUN mkdir -p backend/models && chown -R posefit:posefit backend/models

USER posefit

ENV PATH=/home/posefit/.local/bin:$PATH \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    POSEFIT_ENV=production

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
    CMD curl -fsS http://localhost:8000/api/health || exit 1

CMD ["uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "2"]
