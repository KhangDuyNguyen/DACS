"""
PoseFit FastAPI entry point.
Run: uvicorn backend.main:app --reload
Docs: http://localhost:8000/docs
"""
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException

from . import config
from .logger import get_logger
from .middleware.security_headers import SecurityHeadersMiddleware
from .middleware.rate_limit import limiter, SLOWAPI_AVAILABLE, RateLimitExceeded
from .routers import (
    auth, exercises, sessions, progress, pose, products, orders, admin,
    reviews, wishlist, coupons,   # Giai đoạn 3
    plans,                         # Giai đoạn 4
    cart,                          # Giai đoạn 5
)

log = get_logger(__name__)

app = FastAPI(title="PoseFit API", version="1.0.0", description="AI Fitness Web App")

# ---------------------------------------------------------------------------
# CORS — đọc từ config (env-driven)
# ---------------------------------------------------------------------------
app.add_middleware(
    CORSMiddleware,
    allow_origins=config.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["*"],
)

# ---------------------------------------------------------------------------
# Security headers — X-Content-Type-Options, X-Frame-Options, CSP, HSTS (prod)
# ---------------------------------------------------------------------------
app.add_middleware(SecurityHeadersMiddleware)

# ---------------------------------------------------------------------------
# Rate limit (slowapi) — chỉ register khi available + enabled
# ---------------------------------------------------------------------------
if SLOWAPI_AVAILABLE and config.RATE_LIMIT_ENABLED:
    app.state.limiter = limiter

    @app.exception_handler(RateLimitExceeded)
    async def rate_limit_handler(request: Request, exc: RateLimitExceeded):
        return JSONResponse(
            status_code=429,
            content={
                "success": False,
                "message": "Quá nhiều request — vui lòng thử lại sau",
                "data": {"retry_after_seconds": getattr(exc, "retry_after", 60)},
            },
            headers={"Retry-After": str(getattr(exc, "retry_after", 60))},
        )


# ---------------------------------------------------------------------------
# Unified error response: { success: false, message: "..." }
# ---------------------------------------------------------------------------
@app.exception_handler(StarletteHTTPException)
async def http_handler(request: Request, exc: StarletteHTTPException):
    return JSONResponse(
        status_code=exc.status_code,
        content={"success": False, "message": str(exc.detail), "data": None},
    )


@app.exception_handler(RequestValidationError)
async def validation_handler(request: Request, exc: RequestValidationError):
    raw = exc.errors()
    msg = raw[0]["msg"] if raw else "Dữ liệu không hợp lệ"
    sanitized = []
    for e in raw:
        item = {k: v for k, v in e.items() if k != "ctx"}
        item["loc"] = list(item.get("loc", []))
        sanitized.append(item)
    return JSONResponse(
        status_code=422,
        content={"success": False, "message": msg, "data": sanitized},
    )


@app.exception_handler(Exception)
async def generic_handler(request: Request, exc: Exception):
    return JSONResponse(
        status_code=500,
        content={"success": False, "message": f"Lỗi máy chủ: {exc}", "data": None},
    )


# ---------------------------------------------------------------------------
# Routers
# ---------------------------------------------------------------------------
app.include_router(auth.router)
app.include_router(exercises.router)
app.include_router(sessions.router)
app.include_router(progress.router)
app.include_router(pose.router)
app.include_router(products.router)
app.include_router(orders.router)
app.include_router(admin.router)
# Giai đoạn 3
app.include_router(reviews.router)
app.include_router(wishlist.router)
app.include_router(coupons.router)
# Giai đoạn 4
app.include_router(plans.router)
# Giai đoạn 5
app.include_router(cart.router)


@app.on_event("startup")
def _auto_seed_sqlite():
    """Khi chạy mode SQLite (test mode hoặc thiếu pyodbc) — auto-seed nếu DB rỗng.
    Đảm bảo demo accounts (admin@posefit.vn / vana@example.com) login được ngay."""
    from .db.conn import USE_SQLITE, get_conn, q_one
    if not USE_SQLITE:
        return
    try:
        with get_conn() as conn:
            row = q_one(conn, "SELECT COUNT(*) AS n FROM Users")
            if row and row.get("n", 0) > 0:
                return
        from .db.seed_test import seed_all
        seed_all()
        log.info("SQLite seed OK", extra={"accounts": "admin@posefit.vn,vana@example.com"})
    except Exception as e:
        log.warning("Auto-seed skipped", extra={"err": repr(e)})


@app.get("/")
def root():
    return {"success": True, "message": "PoseFit API đang chạy", "docs": "/docs"}


@app.get("/api/health")
def health():
    from .db.conn import USE_SQLITE
    return {"success": True, "data": {
        "status": "ok",
        "db_mode": "sqlite" if USE_SQLITE else "sqlserver",
        "env": config.ENV,
        "rate_limit": SLOWAPI_AVAILABLE and config.RATE_LIMIT_ENABLED,
    }}
