-- ============================================================================
-- PoseFit Database Schema (SQL Server)
-- ============================================================================
-- Tạo database trước khi chạy script này:
--   CREATE DATABASE PoseFit COLLATE Vietnamese_CI_AS;
--   GO
--   USE PoseFit;
--   GO
-- ============================================================================

USE PoseFit;
GO

-- ============================================================================
-- DROP EXISTING (để re-run script)
-- ============================================================================
IF OBJECT_ID('OrderItems', 'U')      IS NOT NULL DROP TABLE OrderItems;
IF OBJECT_ID('Orders', 'U')          IS NOT NULL DROP TABLE Orders;
IF OBJECT_ID('Products', 'U')        IS NOT NULL DROP TABLE Products;
IF OBJECT_ID('PoseRepLogs', 'U')     IS NOT NULL DROP TABLE PoseRepLogs;
IF OBJECT_ID('WorkoutSessions', 'U') IS NOT NULL DROP TABLE WorkoutSessions;
IF OBJECT_ID('Exercises', 'U')       IS NOT NULL DROP TABLE Exercises;
IF OBJECT_ID('UserProgress', 'U')    IS NOT NULL DROP TABLE UserProgress;
IF OBJECT_ID('Users', 'U')           IS NOT NULL DROP TABLE Users;
GO

-- ============================================================================
-- USERS
-- ============================================================================
CREATE TABLE Users (
    UserID         INT IDENTITY(1,1) PRIMARY KEY,
    Username       NVARCHAR(50)  NOT NULL UNIQUE,
    Email          NVARCHAR(100) NOT NULL UNIQUE,
    PasswordHash   NVARCHAR(255) NOT NULL,
    Role           NVARCHAR(20)  NOT NULL DEFAULT N'User',  -- 'Admin' | 'User'
    FullName       NVARCHAR(100) NULL,
    AvatarURL      NVARCHAR(500) NULL,
    Height         FLOAT         NULL,                       -- cm (cho BMI)
    DateOfBirth    DATE          NULL,                       -- ngày sinh
    Gender         NVARCHAR(10)  NULL,                       -- 'Male'|'Female'|'Other'
    CreatedAt      DATETIME2     NOT NULL DEFAULT SYSUTCDATETIME(),
    LastLogin      DATETIME2     NULL,
    IsActive       BIT           NOT NULL DEFAULT 1
);
CREATE INDEX IX_Users_Email   ON Users(Email);
CREATE INDEX IX_Users_Role    ON Users(Role);
GO

-- ============================================================================
-- EXERCISES
-- ============================================================================
CREATE TABLE Exercises (
    ExerciseID        INT IDENTITY(1,1) PRIMARY KEY,
    Name              NVARCHAR(100) NOT NULL,
    Category          NVARCHAR(50)  NOT NULL,
    Description       NVARCHAR(MAX) NULL,
    DifficultyLevel   INT           NOT NULL CHECK (DifficultyLevel BETWEEN 1 AND 5),
    TargetMuscle      NVARCHAR(100) NULL,
    Instructions      NVARCHAR(MAX) NULL,
    VideoURL          NVARCHAR(500) NULL,
    ThumbnailURL      NVARCHAR(500) NULL,
    CaloriesPerRep    DECIMAL(5,2)  NOT NULL DEFAULT 0.5
);
CREATE INDEX IX_Exercises_Category ON Exercises(Category);
GO

-- ============================================================================
-- WORKOUT SESSIONS
-- ============================================================================
CREATE TABLE WorkoutSessions (
    SessionID        INT IDENTITY(1,1) PRIMARY KEY,
    UserID           INT NOT NULL,
    ExerciseID       INT NOT NULL,
    StartTime        DATETIME2 NOT NULL DEFAULT SYSUTCDATETIME(),
    EndTime          DATETIME2 NULL,
    TotalReps        INT       NOT NULL DEFAULT 0,
    AvgFormScore     DECIMAL(5,2) NOT NULL DEFAULT 0,
    CaloriesBurned   DECIMAL(8,2) NOT NULL DEFAULT 0,
    Notes            NVARCHAR(500) NULL,
    CONSTRAINT FK_WS_User     FOREIGN KEY (UserID)     REFERENCES Users(UserID)     ON DELETE CASCADE,
    CONSTRAINT FK_WS_Exercise FOREIGN KEY (ExerciseID) REFERENCES Exercises(ExerciseID)
);
CREATE INDEX IX_WS_UserID    ON WorkoutSessions(UserID);
CREATE INDEX IX_WS_StartTime ON WorkoutSessions(StartTime);
GO

-- ============================================================================
-- POSE REP LOGS
-- ============================================================================
CREATE TABLE PoseRepLogs (
    RepID         INT IDENTITY(1,1) PRIMARY KEY,
    SessionID     INT NOT NULL,
    RepNumber     INT NOT NULL,
    Timestamp     DATETIME2 NOT NULL DEFAULT SYSUTCDATETIME(),
    PoseScore     DECIMAL(5,2) NOT NULL CHECK (PoseScore BETWEEN 0 AND 100),
    JointAngles   NVARCHAR(MAX) NULL,  -- JSON string
    FeedbackNote  NVARCHAR(500) NULL,
    CONSTRAINT FK_PRL_Session FOREIGN KEY (SessionID) REFERENCES WorkoutSessions(SessionID) ON DELETE CASCADE
);
CREATE INDEX IX_PRL_SessionID ON PoseRepLogs(SessionID);
GO

-- ============================================================================
-- PRODUCTS
-- ============================================================================
CREATE TABLE Products (
    ProductID      INT IDENTITY(1,1) PRIMARY KEY,
    Name           NVARCHAR(200) NOT NULL,
    Category       NVARCHAR(50)  NOT NULL,
    Price          DECIMAL(12,2) NOT NULL,
    OriginalPrice  DECIMAL(12,2) NULL,
    StockQty       INT NOT NULL DEFAULT 0,
    Description    NVARCHAR(MAX) NULL,
    ImageURL       NVARCHAR(500) NULL,
    IsActive       BIT NOT NULL DEFAULT 1,
    CreatedAt      DATETIME2 NOT NULL DEFAULT SYSUTCDATETIME()
);
CREATE INDEX IX_Products_Category  ON Products(Category);
CREATE INDEX IX_Products_CreatedAt ON Products(CreatedAt);
GO

-- ============================================================================
-- ORDERS
-- ============================================================================
CREATE TABLE Orders (
    OrderID          INT IDENTITY(1,1) PRIMARY KEY,
    UserID           INT NOT NULL,
    TotalAmount      DECIMAL(12,2) NOT NULL,
    Status           NVARCHAR(30) NOT NULL DEFAULT N'Pending',  -- Pending/Confirmed/Shipped/Delivered/Cancelled
    PaymentMethod    NVARCHAR(30) NOT NULL DEFAULT N'COD',
    ShippingAddress  NVARCHAR(500) NOT NULL,
    CustomerName     NVARCHAR(100) NULL,
    CustomerPhone    NVARCHAR(20)  NULL,
    Notes            NVARCHAR(500) NULL,
    CreatedAt        DATETIME2 NOT NULL DEFAULT SYSUTCDATETIME(),
    UpdatedAt        DATETIME2 NOT NULL DEFAULT SYSUTCDATETIME(),
    CONSTRAINT FK_Orders_User FOREIGN KEY (UserID) REFERENCES Users(UserID) ON DELETE CASCADE
);
CREATE INDEX IX_Orders_UserID    ON Orders(UserID);
CREATE INDEX IX_Orders_CreatedAt ON Orders(CreatedAt);
GO

-- ============================================================================
-- ORDER ITEMS
-- ============================================================================
CREATE TABLE OrderItems (
    ItemID     INT IDENTITY(1,1) PRIMARY KEY,
    OrderID    INT NOT NULL,
    ProductID  INT NOT NULL,
    Quantity   INT NOT NULL CHECK (Quantity > 0),
    UnitPrice  DECIMAL(12,2) NOT NULL,
    CONSTRAINT FK_OI_Order   FOREIGN KEY (OrderID)   REFERENCES Orders(OrderID) ON DELETE CASCADE,
    CONSTRAINT FK_OI_Product FOREIGN KEY (ProductID) REFERENCES Products(ProductID)
);
CREATE INDEX IX_OI_OrderID ON OrderItems(OrderID);
GO

-- ============================================================================
-- USER PROGRESS
-- ============================================================================
CREATE TABLE UserProgress (
    ProgressID     INT IDENTITY(1,1) PRIMARY KEY,
    UserID         INT NOT NULL,
    RecordDate     DATE NOT NULL,
    Weight         DECIMAL(5,2) NULL,
    BodyFat        DECIMAL(5,2) NULL,
    TotalCalories  DECIMAL(8,2) NOT NULL DEFAULT 0,
    WorkoutCount   INT NOT NULL DEFAULT 0,
    StreakDays     INT NOT NULL DEFAULT 0,
    CONSTRAINT FK_UP_User FOREIGN KEY (UserID) REFERENCES Users(UserID) ON DELETE CASCADE,
    CONSTRAINT UQ_UP_UserDate UNIQUE (UserID, RecordDate)
);
CREATE INDEX IX_UP_UserID     ON UserProgress(UserID);
CREATE INDEX IX_UP_RecordDate ON UserProgress(RecordDate);
GO

-- ============================================================================
-- Giai đoạn 1 — Bảo mật: PasswordResetTokens + AuditLogs
-- ============================================================================
CREATE TABLE PasswordResetTokens (
    TokenID    INT IDENTITY(1,1) PRIMARY KEY,
    UserID     INT NOT NULL FOREIGN KEY REFERENCES Users(UserID) ON DELETE CASCADE,
    OTPHash    NVARCHAR(128) NOT NULL,        -- sha256 hex (KHÔNG store plain OTP)
    ExpiresAt  DATETIME2 NOT NULL,
    UsedAt     DATETIME2 NULL,
    CreatedAt  DATETIME2 DEFAULT SYSUTCDATETIME(),
    IPAddress  NVARCHAR(64) NULL
);
GO
CREATE INDEX IX_PRT_User ON PasswordResetTokens(UserID, ExpiresAt);
CREATE INDEX IX_PRT_Used ON PasswordResetTokens(UsedAt);
GO

CREATE TABLE AuditLogs (
    LogID      BIGINT IDENTITY(1,1) PRIMARY KEY,
    UserID     INT NULL FOREIGN KEY REFERENCES Users(UserID) ON DELETE SET NULL,
    Action     NVARCHAR(64)  NOT NULL,        -- 'login_success' | 'register' | 'admin_create_product' ...
    TargetType NVARCHAR(32)  NULL,             -- 'product' | 'order' | 'user' ...
    TargetID   INT NULL,
    IPAddress  NVARCHAR(64)  NULL,
    UserAgent  NVARCHAR(512) NULL,
    Detail     NVARCHAR(MAX) NULL,             -- JSON optional
    CreatedAt  DATETIME2 DEFAULT SYSUTCDATETIME()
);
GO
CREATE INDEX IX_Audit_User   ON AuditLogs(UserID, CreatedAt DESC);
CREATE INDEX IX_Audit_Action ON AuditLogs(Action, CreatedAt DESC);
GO

-- ============================================================================
-- Giai đoạn 3 — Tables mới + columns + indexes + soft delete
-- ============================================================================

-- Cache CurrentWeight cho /me (tránh subquery)
ALTER TABLE Users ADD CurrentWeight DECIMAL(5,2) NULL;
GO

-- Soft delete + coupon cho Orders
ALTER TABLE Orders ADD CouponCode NVARCHAR(32) NULL;
ALTER TABLE Orders ADD DiscountAmount DECIMAL(10,2) DEFAULT 0;
ALTER TABLE Orders ADD DeletedAt DATETIME2 NULL;
GO

ALTER TABLE WorkoutSessions ADD DeletedAt DATETIME2 NULL;
GO

-- Indexes bổ sung
CREATE INDEX IX_Orders_Status ON Orders(Status, CreatedAt DESC);
CREATE INDEX IX_Products_ActiveCat ON Products(IsActive, Category);
CREATE INDEX IX_Sessions_UserTime ON WorkoutSessions(UserID, StartTime DESC);
GO

-- Categories
CREATE TABLE Categories (
    CategoryID  INT IDENTITY(1,1) PRIMARY KEY,
    Name        NVARCHAR(100) NOT NULL,
    Type        NVARCHAR(20)  NOT NULL CHECK(Type IN ('exercise','product')),
    Slug        NVARCHAR(80)  NOT NULL UNIQUE,
    Description NVARCHAR(500) NULL,
    CreatedAt   DATETIME2 DEFAULT SYSUTCDATETIME()
);
GO

-- Reviews
CREATE TABLE Reviews (
    ReviewID  INT IDENTITY(1,1) PRIMARY KEY,
    UserID    INT NOT NULL FOREIGN KEY REFERENCES Users(UserID) ON DELETE CASCADE,
    ProductID INT NOT NULL FOREIGN KEY REFERENCES Products(ProductID) ON DELETE CASCADE,
    Rating    INT NOT NULL CHECK(Rating BETWEEN 1 AND 5),
    Comment   NVARCHAR(1000) NULL,
    CreatedAt DATETIME2 DEFAULT SYSUTCDATETIME(),
    UpdatedAt DATETIME2 DEFAULT SYSUTCDATETIME(),
    CONSTRAINT UQ_Reviews_UserProduct UNIQUE(UserID, ProductID)
);
GO
CREATE INDEX IX_Reviews_Product ON Reviews(ProductID, CreatedAt DESC);
GO

-- Wishlists (composite PK)
CREATE TABLE Wishlists (
    UserID    INT NOT NULL FOREIGN KEY REFERENCES Users(UserID) ON DELETE CASCADE,
    ProductID INT NOT NULL FOREIGN KEY REFERENCES Products(ProductID) ON DELETE CASCADE,
    AddedAt   DATETIME2 DEFAULT SYSUTCDATETIME(),
    PRIMARY KEY(UserID, ProductID)
);
GO
CREATE INDEX IX_Wishlists_User ON Wishlists(UserID, AddedAt DESC);
GO

-- WorkoutPlans
CREATE TABLE WorkoutPlans (
    PlanID        INT IDENTITY(1,1) PRIMARY KEY,
    Name          NVARCHAR(200) NOT NULL,
    Description   NVARCHAR(1000) NULL,
    Difficulty    INT NOT NULL DEFAULT 1 CHECK(Difficulty BETWEEN 1 AND 5),
    DurationWeeks INT NOT NULL DEFAULT 4,
    ImageURL      NVARCHAR(500) NULL,
    IsActive      BIT DEFAULT 1,
    CreatedAt     DATETIME2 DEFAULT SYSUTCDATETIME()
);
GO

CREATE TABLE WorkoutPlanExercises (
    PlanID     INT NOT NULL FOREIGN KEY REFERENCES WorkoutPlans(PlanID) ON DELETE CASCADE,
    ExerciseID INT NOT NULL FOREIGN KEY REFERENCES Exercises(ExerciseID),
    DayOfWeek  INT NOT NULL CHECK(DayOfWeek BETWEEN 1 AND 7),
    Sets       INT NOT NULL DEFAULT 3,
    Reps       INT NOT NULL DEFAULT 10,
    OrderIndex INT NOT NULL DEFAULT 0,
    PRIMARY KEY(PlanID, ExerciseID, DayOfWeek)
);
GO

CREATE TABLE UserPlans (
    UserID     INT NOT NULL FOREIGN KEY REFERENCES Users(UserID) ON DELETE CASCADE,
    PlanID     INT NOT NULL FOREIGN KEY REFERENCES WorkoutPlans(PlanID),
    StartedAt  DATETIME2 DEFAULT SYSUTCDATETIME(),
    CurrentDay INT DEFAULT 1,
    Completed  BIT DEFAULT 0,
    PRIMARY KEY(UserID, PlanID)
);
GO

-- Coupons
CREATE TABLE Coupons (
    Code            NVARCHAR(32) PRIMARY KEY,
    DiscountPercent INT NOT NULL CHECK(DiscountPercent BETWEEN 1 AND 90),
    MinAmount       DECIMAL(10,2) NOT NULL DEFAULT 0,
    ExpiresAt       DATETIME2 NULL,
    MaxUses         INT NULL,
    UsedCount       INT DEFAULT 0,
    IsActive        BIT DEFAULT 1,
    CreatedAt       DATETIME2 DEFAULT SYSUTCDATETIME()
);
GO
CREATE INDEX IX_Coupons_Active ON Coupons(IsActive, ExpiresAt);
GO

-- Backfill CurrentWeight từ UserProgress (1 lần khi migrate prod)
UPDATE Users
SET CurrentWeight = (
    SELECT TOP 1 Weight FROM UserProgress
    WHERE UserID = Users.UserID AND Weight IS NOT NULL
    ORDER BY RecordDate DESC
);
GO

-- =============================================================================
-- Giai đoạn 5 — CartItems
-- =============================================================================
CREATE TABLE CartItems (
    UserID    INT NOT NULL FOREIGN KEY REFERENCES Users(UserID) ON DELETE CASCADE,
    ProductID INT NOT NULL FOREIGN KEY REFERENCES Products(ProductID) ON DELETE CASCADE,
    Quantity  INT NOT NULL CHECK(Quantity > 0),
    AddedAt   DATETIME2 DEFAULT SYSUTCDATETIME(),
    UpdatedAt DATETIME2 DEFAULT SYSUTCDATETIME(),
    PRIMARY KEY(UserID, ProductID)
);
GO
CREATE INDEX IX_Cart_User ON CartItems(UserID, UpdatedAt DESC);
GO

PRINT N'=== Schema created successfully. Run seed.sql next. ===';
GO
