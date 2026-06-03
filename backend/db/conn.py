"""
Database abstraction.
- Production: pyodbc + SQL Server
- Test mode  (POSEFIT_TEST_MODE=1): sqlite3 in-memory
Routers chỉ gọi: get_conn(), q_one(), q_all(), exec_sql(), last_id(), paginate_sql()
"""
import sqlite3
from contextlib import contextmanager
from .. import config

_pyodbc = None
if not config.TEST_MODE:
    try:
        import pyodbc as _pyodbc  # noqa
    except ImportError:
        _pyodbc = None

USE_SQLITE = config.TEST_MODE or (_pyodbc is None)

# ---------------------------------------------------------------------------
# Persistent SQLite for tests (in-memory shared across calls in same process)
# ---------------------------------------------------------------------------
_sqlite_conn: sqlite3.Connection | None = None


def _get_sqlite() -> sqlite3.Connection:
    global _sqlite_conn
    if _sqlite_conn is None:
        _sqlite_conn = sqlite3.connect(":memory:", check_same_thread=False)
        _sqlite_conn.row_factory = sqlite3.Row
        _init_sqlite_schema(_sqlite_conn)
    return _sqlite_conn


def reset_sqlite() -> None:
    """Pytest fixture support — drop and recreate."""
    global _sqlite_conn
    if _sqlite_conn is not None:
        _sqlite_conn.close()
    _sqlite_conn = None


def _init_sqlite_schema(conn: sqlite3.Connection) -> None:
    """Schema tương đương SQL Server, viết bằng SQLite syntax."""
    cur = conn.cursor()
    cur.executescript("""
    CREATE TABLE Users (
        UserID INTEGER PRIMARY KEY AUTOINCREMENT,
        Username TEXT NOT NULL UNIQUE,
        Email TEXT NOT NULL UNIQUE,
        PasswordHash TEXT NOT NULL,
        Role TEXT NOT NULL DEFAULT 'User',
        FullName TEXT, AvatarURL TEXT,
        Height REAL, DateOfBirth TEXT, Gender TEXT,
        CurrentWeight REAL,             -- Giai đoạn 3: cache để tránh subquery /me
        CreatedAt TEXT DEFAULT CURRENT_TIMESTAMP,
        LastLogin TEXT, IsActive INTEGER DEFAULT 1
    );
    CREATE TABLE Exercises (
        ExerciseID INTEGER PRIMARY KEY AUTOINCREMENT,
        Name TEXT NOT NULL, Category TEXT NOT NULL,
        Description TEXT, DifficultyLevel INTEGER NOT NULL,
        TargetMuscle TEXT, Instructions TEXT,
        VideoURL TEXT, ThumbnailURL TEXT,
        CaloriesPerRep REAL DEFAULT 0.5
    );
    CREATE TABLE WorkoutSessions (
        SessionID INTEGER PRIMARY KEY AUTOINCREMENT,
        UserID INTEGER NOT NULL, ExerciseID INTEGER NOT NULL,
        StartTime TEXT DEFAULT CURRENT_TIMESTAMP,
        EndTime TEXT, TotalReps INTEGER DEFAULT 0,
        AvgFormScore REAL DEFAULT 0, CaloriesBurned REAL DEFAULT 0, Notes TEXT,
        DeletedAt TEXT NULL              -- Giai đoạn 3: soft delete
    );
    CREATE INDEX idx_sessions_user_time ON WorkoutSessions(UserID, StartTime DESC);
    CREATE TABLE PoseRepLogs (
        RepID INTEGER PRIMARY KEY AUTOINCREMENT,
        SessionID INTEGER NOT NULL, RepNumber INTEGER NOT NULL,
        Timestamp TEXT DEFAULT CURRENT_TIMESTAMP,
        PoseScore REAL NOT NULL, JointAngles TEXT, FeedbackNote TEXT
    );
    CREATE TABLE Products (
        ProductID INTEGER PRIMARY KEY AUTOINCREMENT,
        Name TEXT NOT NULL, Category TEXT NOT NULL,
        Price REAL NOT NULL, OriginalPrice REAL,
        StockQty INTEGER DEFAULT 0, Description TEXT, ImageURL TEXT,
        IsActive INTEGER DEFAULT 1, CreatedAt TEXT DEFAULT CURRENT_TIMESTAMP
    );
    CREATE INDEX idx_products_active_cat ON Products(IsActive, Category);
    CREATE TABLE Orders (
        OrderID INTEGER PRIMARY KEY AUTOINCREMENT,
        UserID INTEGER NOT NULL, TotalAmount REAL NOT NULL,
        Status TEXT DEFAULT 'Pending', PaymentMethod TEXT DEFAULT 'COD',
        ShippingAddress TEXT NOT NULL,
        CustomerName TEXT, CustomerPhone TEXT, Notes TEXT,
        CouponCode TEXT NULL,            -- Giai đoạn 3
        DiscountAmount REAL DEFAULT 0,
        DeletedAt TEXT NULL,             -- Giai đoạn 3: soft delete
        CreatedAt TEXT DEFAULT CURRENT_TIMESTAMP,
        UpdatedAt TEXT DEFAULT CURRENT_TIMESTAMP
    );
    CREATE INDEX idx_orders_status ON Orders(Status, CreatedAt DESC);
    CREATE TABLE OrderItems (
        ItemID INTEGER PRIMARY KEY AUTOINCREMENT,
        OrderID INTEGER NOT NULL, ProductID INTEGER NOT NULL,
        Quantity INTEGER NOT NULL, UnitPrice REAL NOT NULL
    );
    CREATE TABLE UserProgress (
        ProgressID INTEGER PRIMARY KEY AUTOINCREMENT,
        UserID INTEGER NOT NULL, RecordDate TEXT NOT NULL,
        Weight REAL, BodyFat REAL,
        TotalCalories REAL DEFAULT 0,
        WorkoutCount INTEGER DEFAULT 0,
        StreakDays INTEGER DEFAULT 0,
        UNIQUE(UserID, RecordDate)
    );

    -- Giai đoạn 1 — bảo mật ---------------------------------------------------
    CREATE TABLE PasswordResetTokens (
        TokenID INTEGER PRIMARY KEY AUTOINCREMENT,
        UserID INTEGER NOT NULL,
        OTPHash TEXT NOT NULL,           -- sha256(otp) — KHÔNG bao giờ store plain
        ExpiresAt TEXT NOT NULL,         -- ISO datetime UTC
        UsedAt TEXT,                     -- NULL nếu chưa dùng
        CreatedAt TEXT DEFAULT CURRENT_TIMESTAMP,
        IPAddress TEXT
    );
    CREATE INDEX idx_prt_user ON PasswordResetTokens(UserID, ExpiresAt);

    CREATE TABLE AuditLogs (
        LogID INTEGER PRIMARY KEY AUTOINCREMENT,
        UserID INTEGER,                  -- NULL khi action xảy ra trước login (vd. failed login)
        Action TEXT NOT NULL,            -- 'login_success' | 'register' | 'change_password' | 'forgot_password_request' | 'admin_*' ...
        TargetType TEXT,                 -- 'product' | 'order' | 'user' ...
        TargetID INTEGER,
        IPAddress TEXT,
        UserAgent TEXT,
        Detail TEXT,                     -- JSON string optional
        CreatedAt TEXT DEFAULT CURRENT_TIMESTAMP
    );
    CREATE INDEX idx_audit_user ON AuditLogs(UserID, CreatedAt);
    CREATE INDEX idx_audit_action ON AuditLogs(Action, CreatedAt);

    -- =========================================================================
    -- Giai đoạn 3 — Tables mới: Categories, Reviews, Wishlists, Plans, Coupons
    -- =========================================================================
    CREATE TABLE Categories (
        CategoryID INTEGER PRIMARY KEY AUTOINCREMENT,
        Name TEXT NOT NULL,
        Type TEXT NOT NULL CHECK(Type IN ('exercise', 'product')),
        Slug TEXT NOT NULL UNIQUE,
        Description TEXT,
        CreatedAt TEXT DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE Reviews (
        ReviewID INTEGER PRIMARY KEY AUTOINCREMENT,
        UserID INTEGER NOT NULL,
        ProductID INTEGER NOT NULL,
        Rating INTEGER NOT NULL CHECK(Rating BETWEEN 1 AND 5),
        Comment TEXT,
        CreatedAt TEXT DEFAULT CURRENT_TIMESTAMP,
        UpdatedAt TEXT DEFAULT CURRENT_TIMESTAMP,
        UNIQUE(UserID, ProductID)
    );
    CREATE INDEX idx_reviews_product ON Reviews(ProductID, CreatedAt DESC);

    CREATE TABLE Wishlists (
        UserID INTEGER NOT NULL,
        ProductID INTEGER NOT NULL,
        AddedAt TEXT DEFAULT CURRENT_TIMESTAMP,
        PRIMARY KEY(UserID, ProductID)
    );
    CREATE INDEX idx_wishlists_user ON Wishlists(UserID, AddedAt DESC);

    CREATE TABLE WorkoutPlans (
        PlanID INTEGER PRIMARY KEY AUTOINCREMENT,
        Name TEXT NOT NULL,
        Description TEXT,
        Difficulty INTEGER NOT NULL DEFAULT 1 CHECK(Difficulty BETWEEN 1 AND 5),
        DurationWeeks INTEGER NOT NULL DEFAULT 4,
        ImageURL TEXT,
        IsActive INTEGER DEFAULT 1,
        CreatedAt TEXT DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE WorkoutPlanExercises (
        PlanID INTEGER NOT NULL,
        ExerciseID INTEGER NOT NULL,
        DayOfWeek INTEGER NOT NULL CHECK(DayOfWeek BETWEEN 1 AND 7),
        Sets INTEGER NOT NULL DEFAULT 3,
        Reps INTEGER NOT NULL DEFAULT 10,
        OrderIndex INTEGER NOT NULL DEFAULT 0,
        PRIMARY KEY(PlanID, ExerciseID, DayOfWeek)
    );

    CREATE TABLE UserPlans (
        UserID INTEGER NOT NULL,
        PlanID INTEGER NOT NULL,
        StartedAt TEXT DEFAULT CURRENT_TIMESTAMP,
        CurrentDay INTEGER DEFAULT 1,
        Completed INTEGER DEFAULT 0,
        PRIMARY KEY(UserID, PlanID)
    );

    CREATE TABLE Coupons (
        Code TEXT PRIMARY KEY,
        DiscountPercent INTEGER NOT NULL CHECK(DiscountPercent BETWEEN 1 AND 90),
        MinAmount REAL NOT NULL DEFAULT 0,
        ExpiresAt TEXT,
        MaxUses INTEGER,
        UsedCount INTEGER DEFAULT 0,
        IsActive INTEGER DEFAULT 1,
        CreatedAt TEXT DEFAULT CURRENT_TIMESTAMP
    );
    CREATE INDEX idx_coupons_active ON Coupons(IsActive, ExpiresAt);

    -- =========================================================================
    -- Giai đoạn 5 — CartItems (server-side cart sync)
    -- =========================================================================
    CREATE TABLE CartItems (
        UserID INTEGER NOT NULL,
        ProductID INTEGER NOT NULL,
        Quantity INTEGER NOT NULL CHECK(Quantity > 0),
        AddedAt TEXT DEFAULT CURRENT_TIMESTAMP,
        UpdatedAt TEXT DEFAULT CURRENT_TIMESTAMP,
        PRIMARY KEY(UserID, ProductID)
    );
    CREATE INDEX idx_cart_user ON CartItems(UserID, UpdatedAt DESC);
    """)
    conn.commit()


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------
@contextmanager
def get_conn():
    """Yield a DB connection (auto-close)."""
    if USE_SQLITE:
        yield _get_sqlite()  # shared in-memory; no close
        return
    conn = _pyodbc.connect(config.CONN_STR)
    try:
        yield conn
    finally:
        conn.close()


def _row_to_dict(row, cur) -> dict:
    cols = [d[0] for d in cur.description]
    return dict(zip(cols, row))


def q_one(conn, sql: str, params: tuple = ()) -> dict | None:
    cur = conn.cursor()
    cur.execute(sql, params)
    r = cur.fetchone()
    return _row_to_dict(r, cur) if r else None


def q_all(conn, sql: str, params: tuple = ()) -> list[dict]:
    cur = conn.cursor()
    cur.execute(sql, params)
    rows = cur.fetchall()
    return [_row_to_dict(r, cur) for r in rows]


def exec_sql(conn, sql: str, params: tuple = ()):
    cur = conn.cursor()
    cur.execute(sql, params)
    conn.commit()
    return cur


def last_id(conn, cur) -> int:
    """Get last inserted ID. Compatible với SQLite (lastrowid) và SQL Server (SCOPE_IDENTITY)."""
    if USE_SQLITE:
        return int(cur.lastrowid)
    c2 = conn.cursor()
    c2.execute("SELECT SCOPE_IDENTITY() AS id")
    return int(c2.fetchone()[0])


def paginate_sql(base_sql: str, page: int, size: int, order_by: str = "1") -> str:
    """
    Trả về SQL phân trang, tương thích cả SQLite và SQL Server (2012+).
    DEPRECATED — dùng `backend.db.dialect.paginate` cho code mới.
    """
    from .dialect import paginate
    return paginate(base_sql, page, size, order_by)
