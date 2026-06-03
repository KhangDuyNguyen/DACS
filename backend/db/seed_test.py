"""
Insert seed data vào SQLite (test mode).
Gọi từ conftest.py.
"""
import bcrypt
import json
from datetime import datetime, timedelta
from .conn import get_conn, exec_sql

ADMIN_PWD = "Admin@123"
USER_PWD  = "User@123"


def _h(pwd: str) -> str:
    return bcrypt.hashpw(pwd.encode(), bcrypt.gensalt(4)).decode()


def seed_all() -> None:
    """Insert seed data đủ cho mọi test case."""
    with get_conn() as conn:
        admin_h = _h(ADMIN_PWD)
        user_h  = _h(USER_PWD)

        # Users — khớp với README ("admin / vana / thib / hoangc / thid / minh")
        users = [
            ("admin",      "admin@posefit.vn",   admin_h, "Admin", "Admin User"),
            ("nguyenvana", "vana@example.com",   user_h,  "User",  "Nguyễn Văn An"),
            ("tranthib",   "thib@example.com",   user_h,  "User",  "Trần Thị Bích"),
            ("lehoangc",   "hoangc@example.com", user_h,  "User",  "Lê Hoàng Cường"),
            ("phamthid",   "thid@example.com",   user_h,  "User",  "Phạm Thị Dung"),
            ("hoangminh",  "minh@example.com",   user_h,  "User",  "Hoàng Văn Minh"),
        ]
        for u in users:
            exec_sql(conn,
                "INSERT INTO Users (Username, Email, PasswordHash, Role, FullName) VALUES (?, ?, ?, ?, ?)",
                u)

        # Exercises — Giai đoạn 4: thêm Lunge + Bicep Curl + tutorial video URLs
        # Video URL placeholder: trong production thay bằng YouTube embed thật
        VIDEO_BASE = "https://www.youtube.com/embed"
        exercises = [
            ("Squat cơ bản", "Squat", "Bài tập cơ đùi", 1, "Đùi trước",
             "Đứng thẳng, hai chân rộng bằng vai, hạ mông xuống...",
             f"{VIDEO_BASE}/aclHkVaku9U", None, 0.32),
            ("Push-up tiêu chuẩn", "Push-up", "Bài chống đẩy", 2, "Ngực",
             "Hai tay rộng vai, thân thẳng từ đầu đến gót...",
             f"{VIDEO_BASE}/IODxDxX7oi4", None, 0.4),
            ("Plank", "Plank", "Tăng core", 2, "Core",
             "Chống khuỷu tay, thân thẳng, siết bụng...",
             f"{VIDEO_BASE}/pSHjTRCQxIw", None, 0.1),
            ("Burpees", "Cardio", "Toàn thân", 5, "Toàn thân",
             "Squat → đẩy → nhảy lên",
             f"{VIDEO_BASE}/auBLPXO8Fww", None, 0.85),
            ("Crunches", "Core", "Bài bụng", 2, "Bụng",
             "Nằm ngửa, gập thân lên...",
             f"{VIDEO_BASE}/Xyd_fa5zoEU", None, 0.2),
            # Giai đoạn 4 — bài mới
            ("Lunge cơ bản", "Lunge", "Bài tập chân + thăng bằng", 2, "Đùi trước, mông",
             "Bước chân ra trước, hạ thấp gối ~90°. Đổi chân.",
             f"{VIDEO_BASE}/QOVaHwm-Q6U", None, 0.35),
            ("Bicep curl", "Cardio", "Tay với tạ tay", 1, "Bicep",
             "Hai tay cầm tạ, co lên đỉnh, hạ chậm.",
             f"{VIDEO_BASE}/ykJmrZ5v0Oo", None, 0.25),
        ]
        for e in exercises:
            exec_sql(conn,
                "INSERT INTO Exercises (Name, Category, Description, DifficultyLevel, TargetMuscle, Instructions, VideoURL, ThumbnailURL, CaloriesPerRep) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                e)

        # Products
        products = [
            ("Whey Protein 2kg", "Thực phẩm", 1290000, 1490000, 50, "Whey cao cấp", None, 1),
            ("BCAA 30 gói", "Thực phẩm", 650000, 790000, 80, "BCAA tăng cơ", None, 1),
            ("Tạ tay 20kg", "Thiết bị", 1990000, 2490000, 15, "Tạ điều chỉnh", None, 1),
            ("Thảm Yoga 6mm", "Thiết bị", 290000, 390000, 100, "Thảm cao su", None, 1),
            ("Glutamine 300g", "Thực phẩm", 590000, 690000, 0, "Hết hàng", None, 1),
            ("Omega-3 Fish Oil 90 viên", "Thực phẩm", 350000, 450000, 60, "Dầu cá hỗ trợ tim mạch", None, 1),
            ("Dây nhảy thể thao có đếm số", "Thiết bị", 159000, 199000, 75, "Dây nhảy có đếm calo", None, 1),
            ("Push-up Bar tay cầm gấp gọn", "Thiết bị", 189000, 249000, 55, "Tay cầm chống đẩy", None, 1),
        ]
        for p in products:
            exec_sql(conn,
                "INSERT INTO Products (Name, Category, Price, OriginalPrice, StockQty, Description, ImageURL, IsActive) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                p)

        # Sessions cho user 2 — 5 ngày liên tiếp gần nhất (streak=5)
        for i in range(5):
            start = (datetime.utcnow() - timedelta(days=i)).isoformat()
            end   = (datetime.utcnow() - timedelta(days=i, minutes=-15)).isoformat()
            exec_sql(conn,
                "INSERT INTO WorkoutSessions (UserID, ExerciseID, StartTime, EndTime, TotalReps, AvgFormScore, CaloriesBurned) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (2, (i % 3) + 1, start, end, 10 + i, 75.0 + i, 50.0 + i * 5))

        # Progress 7 ngày — vana@ có streak=5 (5 ngày tập gần nhất)
        for d in range(7):
            date = (datetime.utcnow() - timedelta(days=d)).date().isoformat()
            streak_for_day = max(0, 5 - d) if d < 5 else 0
            exec_sql(conn,
                "INSERT INTO UserProgress (UserID, RecordDate, Weight, BodyFat, TotalCalories, WorkoutCount, StreakDays) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (2, date, 70.0 + d * 0.1, 18.0, 200.0, 1, streak_for_day))

        # Backfill Users.CurrentWeight cho user 2 (weight gần nhất)
        exec_sql(conn, "UPDATE Users SET CurrentWeight=? WHERE UserID=?", (70.0, 2))

        # 1 order
        exec_sql(conn,
            "INSERT INTO Orders (UserID, TotalAmount, Status, PaymentMethod, ShippingAddress, CustomerName, CustomerPhone) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (2, 1290000, "Delivered", "COD", "123 ABC Q1 HCM", "Nguyễn Văn An", "0901234567"))
        exec_sql(conn,
            "INSERT INTO OrderItems (OrderID, ProductID, Quantity, UnitPrice) VALUES (?, ?, ?, ?)",
            (1, 1, 1, 1290000))

        # ----- Giai đoạn 3 — Reviews seed -----
        # vana@ review whey 5 sao + thib@ review BCAA 4 sao
        exec_sql(conn,
            "INSERT INTO Reviews (UserID, ProductID, Rating, Comment) VALUES (?, ?, ?, ?)",
            (2, 1, 5, "Whey ngon, ship nhanh"))
        exec_sql(conn,
            "INSERT INTO Reviews (UserID, ProductID, Rating, Comment) VALUES (?, ?, ?, ?)",
            (3, 2, 4, "BCAA OK, vị hơi nhạt"))

        # ----- Wishlist seed: vana@ thích Tạ tay -----
        exec_sql(conn,
            "INSERT INTO Wishlists (UserID, ProductID) VALUES (?, ?)",
            (2, 3))

        # ----- Coupons seed -----
        future_iso = (datetime.utcnow() + timedelta(days=30)).isoformat()
        past_iso   = (datetime.utcnow() - timedelta(days=1)).isoformat()
        coupons = [
            # code, percent, min_amount, expires, max_uses
            ("WELCOME10",   10,  0,         future_iso, 100),  # Mới, OK
            ("VIP20",       20,  500000,    future_iso, None),  # min 500k, unlimited
            ("EXPIRED5",    5,   0,         past_iso,   100),   # đã hết hạn
            ("USEDOUT",     30,  0,         future_iso, 1),     # max 1, sẽ đầy
        ]
        for c in coupons:
            exec_sql(conn,
                "INSERT INTO Coupons (Code, DiscountPercent, MinAmount, ExpiresAt, MaxUses, UsedCount, IsActive) "
                "VALUES (?, ?, ?, ?, ?, 0, 1)",
                c)
        # USEDOUT đã dùng hết
        exec_sql(conn, "UPDATE Coupons SET UsedCount=1 WHERE Code='USEDOUT'")

        # ----- Giai đoạn 4 — Workout Plans -----
        plans = [
            ("Beginner 4 weeks", "Plan dành cho người mới — tập 3 buổi/tuần", 1, 4, None),
            ("Advanced strength 8 weeks", "Toàn thân nâng cao, full body 5 buổi/tuần", 4, 8, None),
            ("Stretch & Recovery 2 weeks", "Kéo giãn nhẹ nhàng + phục hồi cơ", 2, 2, None),
        ]
        for p in plans:
            exec_sql(conn,
                "INSERT INTO WorkoutPlans (Name, Description, Difficulty, DurationWeeks, ImageURL, IsActive) "
                "VALUES (?, ?, ?, ?, ?, 1)",
                p)

        # Plan 1 (Beginner): T2 Squat + Pushup, T4 Plank, T6 Squat + Lunge
        plan_exercises = [
            (1, 1, 1, 3, 10, 1),   # PlanID=1, Squat, day=1 T2, sets 3, reps 10
            (1, 2, 1, 3, 8, 2),    # Push-up, T2
            (1, 3, 3, 1, 30, 1),   # Plank T4 (1 set 30 sec)
            (1, 1, 5, 3, 12, 1),   # Squat T6
            (1, 6, 5, 3, 8, 2),    # Lunge T6
            # Plan 2 (Advanced): T2/T4/T6/CN
            (2, 1, 1, 5, 15, 1),   # Squat T2
            (2, 6, 1, 4, 10, 2),   # Lunge T2
            (2, 2, 3, 5, 12, 1),   # Push-up T4
            (2, 7, 3, 4, 12, 2),   # Bicep curl T4
            (2, 3, 5, 1, 60, 1),   # Plank T6 (60 sec)
            (2, 4, 5, 3, 10, 2),   # Burpees T6
            (2, 5, 7, 4, 20, 1),   # Crunches CN
        ]
        for pe in plan_exercises:
            exec_sql(conn,
                "INSERT INTO WorkoutPlanExercises "
                "(PlanID, ExerciseID, DayOfWeek, Sets, Reps, OrderIndex) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                pe)
