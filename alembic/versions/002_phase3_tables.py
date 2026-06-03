"""Giai đoạn 3 — tables Categories/Reviews/Wishlists/Plans/Coupons + columns + indexes

Revision ID: 002_phase3_tables
Revises: 001_baseline
Create Date: 2026-01-20 00:00:00
"""
from __future__ import annotations
from typing import Sequence, Union

from alembic import op


revision: str = "002_phase3_tables"
down_revision: Union[str, None] = "001_baseline"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # ----- ALTER TABLE existing -----
    op.execute("ALTER TABLE Users ADD CurrentWeight DECIMAL(5,2) NULL")
    op.execute("ALTER TABLE Orders ADD CouponCode NVARCHAR(32) NULL")
    op.execute("ALTER TABLE Orders ADD DiscountAmount DECIMAL(10,2) DEFAULT 0")
    op.execute("ALTER TABLE Orders ADD DeletedAt DATETIME2 NULL")
    op.execute("ALTER TABLE WorkoutSessions ADD DeletedAt DATETIME2 NULL")

    # ----- Indexes bổ sung -----
    op.execute("CREATE INDEX IX_Orders_Status ON Orders(Status, CreatedAt DESC)")
    op.execute("CREATE INDEX IX_Products_ActiveCat ON Products(IsActive, Category)")
    op.execute("CREATE INDEX IX_Sessions_UserTime ON WorkoutSessions(UserID, StartTime DESC)")

    # ----- New tables -----
    op.execute("""
        CREATE TABLE Categories (
            CategoryID  INT IDENTITY(1,1) PRIMARY KEY,
            Name        NVARCHAR(100) NOT NULL,
            Type        NVARCHAR(20)  NOT NULL CHECK(Type IN ('exercise','product')),
            Slug        NVARCHAR(80)  NOT NULL UNIQUE,
            Description NVARCHAR(500) NULL,
            CreatedAt   DATETIME2 DEFAULT SYSUTCDATETIME()
        )
    """)

    op.execute("""
        CREATE TABLE Reviews (
            ReviewID  INT IDENTITY(1,1) PRIMARY KEY,
            UserID    INT NOT NULL FOREIGN KEY REFERENCES Users(UserID) ON DELETE CASCADE,
            ProductID INT NOT NULL FOREIGN KEY REFERENCES Products(ProductID) ON DELETE CASCADE,
            Rating    INT NOT NULL CHECK(Rating BETWEEN 1 AND 5),
            Comment   NVARCHAR(1000) NULL,
            CreatedAt DATETIME2 DEFAULT SYSUTCDATETIME(),
            UpdatedAt DATETIME2 DEFAULT SYSUTCDATETIME(),
            CONSTRAINT UQ_Reviews_UserProduct UNIQUE(UserID, ProductID)
        )
    """)
    op.execute("CREATE INDEX IX_Reviews_Product ON Reviews(ProductID, CreatedAt DESC)")

    op.execute("""
        CREATE TABLE Wishlists (
            UserID    INT NOT NULL FOREIGN KEY REFERENCES Users(UserID) ON DELETE CASCADE,
            ProductID INT NOT NULL FOREIGN KEY REFERENCES Products(ProductID) ON DELETE CASCADE,
            AddedAt   DATETIME2 DEFAULT SYSUTCDATETIME(),
            PRIMARY KEY(UserID, ProductID)
        )
    """)
    op.execute("CREATE INDEX IX_Wishlists_User ON Wishlists(UserID, AddedAt DESC)")

    op.execute("""
        CREATE TABLE WorkoutPlans (
            PlanID        INT IDENTITY(1,1) PRIMARY KEY,
            Name          NVARCHAR(200) NOT NULL,
            Description   NVARCHAR(1000) NULL,
            Difficulty    INT NOT NULL DEFAULT 1 CHECK(Difficulty BETWEEN 1 AND 5),
            DurationWeeks INT NOT NULL DEFAULT 4,
            ImageURL      NVARCHAR(500) NULL,
            IsActive      BIT DEFAULT 1,
            CreatedAt     DATETIME2 DEFAULT SYSUTCDATETIME()
        )
    """)

    op.execute("""
        CREATE TABLE WorkoutPlanExercises (
            PlanID     INT NOT NULL FOREIGN KEY REFERENCES WorkoutPlans(PlanID) ON DELETE CASCADE,
            ExerciseID INT NOT NULL FOREIGN KEY REFERENCES Exercises(ExerciseID),
            DayOfWeek  INT NOT NULL CHECK(DayOfWeek BETWEEN 1 AND 7),
            Sets       INT NOT NULL DEFAULT 3,
            Reps       INT NOT NULL DEFAULT 10,
            OrderIndex INT NOT NULL DEFAULT 0,
            PRIMARY KEY(PlanID, ExerciseID, DayOfWeek)
        )
    """)

    op.execute("""
        CREATE TABLE UserPlans (
            UserID     INT NOT NULL FOREIGN KEY REFERENCES Users(UserID) ON DELETE CASCADE,
            PlanID     INT NOT NULL FOREIGN KEY REFERENCES WorkoutPlans(PlanID),
            StartedAt  DATETIME2 DEFAULT SYSUTCDATETIME(),
            CurrentDay INT DEFAULT 1,
            Completed  BIT DEFAULT 0,
            PRIMARY KEY(UserID, PlanID)
        )
    """)

    op.execute("""
        CREATE TABLE Coupons (
            Code            NVARCHAR(32) PRIMARY KEY,
            DiscountPercent INT NOT NULL CHECK(DiscountPercent BETWEEN 1 AND 90),
            MinAmount       DECIMAL(10,2) NOT NULL DEFAULT 0,
            ExpiresAt       DATETIME2 NULL,
            MaxUses         INT NULL,
            UsedCount       INT DEFAULT 0,
            IsActive        BIT DEFAULT 1,
            CreatedAt       DATETIME2 DEFAULT SYSUTCDATETIME()
        )
    """)
    op.execute("CREATE INDEX IX_Coupons_Active ON Coupons(IsActive, ExpiresAt)")

    # ----- Backfill CurrentWeight 1 lần -----
    op.execute("""
        UPDATE Users
        SET CurrentWeight = (
            SELECT TOP 1 Weight FROM UserProgress
            WHERE UserID = Users.UserID AND Weight IS NOT NULL
            ORDER BY RecordDate DESC
        )
    """)


def downgrade() -> None:
    # Drop trong thứ tự ngược (FK dependencies)
    op.execute("DROP INDEX IX_Coupons_Active ON Coupons")
    op.execute("DROP TABLE Coupons")
    op.execute("DROP TABLE UserPlans")
    op.execute("DROP TABLE WorkoutPlanExercises")
    op.execute("DROP TABLE WorkoutPlans")
    op.execute("DROP INDEX IX_Wishlists_User ON Wishlists")
    op.execute("DROP TABLE Wishlists")
    op.execute("DROP INDEX IX_Reviews_Product ON Reviews")
    op.execute("DROP TABLE Reviews")
    op.execute("DROP TABLE Categories")

    op.execute("DROP INDEX IX_Sessions_UserTime ON WorkoutSessions")
    op.execute("DROP INDEX IX_Products_ActiveCat ON Products")
    op.execute("DROP INDEX IX_Orders_Status ON Orders")

    op.execute("ALTER TABLE WorkoutSessions DROP COLUMN DeletedAt")
    op.execute("ALTER TABLE Orders DROP COLUMN DeletedAt")
    op.execute("ALTER TABLE Orders DROP COLUMN DiscountAmount")
    op.execute("ALTER TABLE Orders DROP COLUMN CouponCode")
    op.execute("ALTER TABLE Users DROP COLUMN CurrentWeight")
