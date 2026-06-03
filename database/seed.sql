-- ============================================================================
-- PoseFit Seed Data
-- ============================================================================
-- Chạy SAU schema.sql.
-- Password mặc định:
--   admin / Admin@123
--   user* / User@123
-- Hash đã generate sẵn bằng bcrypt (passlib).
-- ============================================================================

USE PoseFit;
GO

SET NOCOUNT ON;

-- ============================================================================
-- USERS (1 admin + 5 users)
-- Bcrypt hash của "Admin@123" và "User@123" — cùng dùng được do bcrypt random salt.
-- Hash dưới đây verify được với passlib.bcrypt.
-- ============================================================================
-- Hash bcrypt verified với passlib==1.7.4 + bcrypt==5.0.0
--   admin: Admin@123
--   các user khác: User@123
INSERT INTO Users (Username, Email, PasswordHash, Role, FullName, AvatarURL) VALUES
(N'admin',      N'admin@posefit.com',    N'$2b$12$b86tVInyYpk7PSKXddG7pe27YT2BNjoIU4cJUDTtiWDvWdGVfOrTa', N'Admin', N'Quản Trị Viên',      N'https://i.pravatar.cc/150?u=admin'),
(N'nguyenvana', N'vana@example.com',     N'$2b$12$K4tQ6WG/hKOznn94rsQEDOgMGGP2oJwbbhKhVZJq9O0Mcog4JkuP6', N'User',  N'Nguyễn Văn An',      N'https://i.pravatar.cc/150?u=vana'),
(N'tranthib',   N'thib@example.com',     N'$2b$12$K4tQ6WG/hKOznn94rsQEDOgMGGP2oJwbbhKhVZJq9O0Mcog4JkuP6', N'User',  N'Trần Thị Bích',      N'https://i.pravatar.cc/150?u=bich'),
(N'lehoangc',   N'hoangc@example.com',   N'$2b$12$K4tQ6WG/hKOznn94rsQEDOgMGGP2oJwbbhKhVZJq9O0Mcog4JkuP6', N'User',  N'Lê Hoàng Cường',     N'https://i.pravatar.cc/150?u=cuong'),
(N'phamthid',   N'thid@example.com',     N'$2b$12$K4tQ6WG/hKOznn94rsQEDOgMGGP2oJwbbhKhVZJq9O0Mcog4JkuP6', N'User',  N'Phạm Thị Dung',      N'https://i.pravatar.cc/150?u=dung'),
(N'hoangmine',  N'minh@example.com',     N'$2b$12$K4tQ6WG/hKOznn94rsQEDOgMGGP2oJwbbhKhVZJq9O0Mcog4JkuP6', N'User',  N'Hoàng Văn Minh',     N'https://i.pravatar.cc/150?u=minh');
GO

-- ============================================================================
-- EXERCISES (20+ bài tập)
-- ============================================================================
INSERT INTO Exercises (Name, Category, Description, DifficultyLevel, TargetMuscle, Instructions, ThumbnailURL, CaloriesPerRep) VALUES
(N'Squat cơ bản',         N'Squat',    N'Bài tập cơ đùi và mông cơ bản, phù hợp cho người mới.',           1, N'Đùi trước, Mông',         N'Đứng thẳng, hai chân rộng bằng vai. Hạ mông xuống như ngồi ghế. Gối không vượt mũi chân.', N'https://images.unsplash.com/photo-1574680096145-d05b474e2155?w=400', 0.32),
(N'Squat sâu',            N'Squat',    N'Squat hạ thấp hơn, kích thích cơ mông tối đa.',                    3, N'Đùi trước, Mông',         N'Hạ mông thấp hơn 90 độ. Giữ lưng thẳng, ngực ưỡn.',                                          N'https://images.unsplash.com/photo-1581009146145-b5ef050c2e1e?w=400', 0.45),
(N'Jump Squat',           N'Squat',    N'Squat kết hợp bật nhảy, đốt calo cao.',                            4, N'Đùi, Bắp chân, Cardio',    N'Squat xuống rồi bật nhảy lên thẳng đứng, tiếp đất nhẹ nhàng.',                              N'https://images.unsplash.com/photo-1599058917765-a780eda07a3e?w=400', 0.6),
(N'Push-up tiêu chuẩn',   N'Push-up',  N'Bài tập ngực, vai, tay sau cơ bản.',                               2, N'Ngực, Vai, Tay sau',       N'Hai tay rộng bằng vai. Hạ ngực xuống gần sàn. Đẩy lên thẳng tay.',                          N'https://images.unsplash.com/photo-1571019613454-1cb2f99b2d8b?w=400', 0.4),
(N'Push-up rộng tay',     N'Push-up',  N'Tập trung vào cơ ngực ngoài.',                                     3, N'Ngực ngoài',              N'Hai tay rộng hơn vai 1.5 lần. Hạ ngực xuống.',                                              N'https://images.unsplash.com/photo-1517836357463-d25dfeac3438?w=400', 0.45),
(N'Diamond Push-up',      N'Push-up',  N'Tập trung vào cơ tay sau, độ khó cao.',                            4, N'Tay sau, Ngực trong',      N'Hai tay tạo hình kim cương dưới ngực. Hạ xuống và đẩy lên.',                                N'https://images.unsplash.com/photo-1530143584546-02191bc84eb5?w=400', 0.55),
(N'Plank',                N'Plank',    N'Tăng cường cơ core, tư thế.',                                      2, N'Core, Vai',               N'Chống khuỷu tay, giữ thân thẳng từ vai đến gót chân. Giữ 30-60s.',                          N'https://images.unsplash.com/photo-1566241142559-40a9552bd6da?w=400', 0.1),
(N'Side Plank',           N'Plank',    N'Tăng cơ chéo bụng và core bên.',                                   3, N'Cơ chéo, Core',           N'Nằm nghiêng, chống một khuỷu tay, nâng hông lên.',                                          N'https://images.unsplash.com/photo-1599447421416-3414500d18a5?w=400', 0.12),
(N'Plank cao',            N'Plank',    N'Plank biến thể với tay duỗi thẳng.',                               2, N'Core, Vai, Tay',           N'Tư thế chống đẩy nhưng giữ tĩnh. Bụng siết.',                                              N'https://images.unsplash.com/photo-1535743686920-55e4145369b9?w=400', 0.1),
(N'Lunges',               N'Cardio',   N'Bài tập chân đơn lẻ, cải thiện thăng bằng.',                       2, N'Đùi trước, Mông',          N'Bước một chân ra trước, hạ gối sau xuống gần sàn.',                                         N'https://images.unsplash.com/photo-1434596922112-19c563067271?w=400', 0.35),
(N'Burpees',              N'Cardio',   N'Bài tập toàn thân cường độ cao.',                                  5, N'Toàn thân',               N'Squat → chống đẩy → bật nhảy. Lặp lại liên tục.',                                          N'https://images.unsplash.com/photo-1601422407692-ec4eeec1d9b3?w=400', 0.85),
(N'Mountain Climber',     N'Cardio',   N'Cardio giả như leo núi tại chỗ.',                                  3, N'Core, Cardio',            N'Tư thế plank cao, luân phiên kéo gối lên ngực nhanh.',                                     N'https://images.unsplash.com/photo-1599058918144-1ae1bcedf08f?w=400', 0.5),
(N'Jumping Jack',         N'Cardio',   N'Khởi động toàn thân.',                                              1, N'Cardio toàn thân',         N'Bật nhảy, dang tay chân ra rồi khép vào.',                                                  N'https://images.unsplash.com/photo-1571902943202-507ec2618e8f?w=400', 0.25),
(N'Crunches',             N'Core',     N'Bài bụng cơ bản.',                                                  2, N'Bụng trên',               N'Nằm ngửa, gập đầu gối. Cuộn lưng trên lên hướng gối.',                                      N'https://images.unsplash.com/photo-1571019613454-1cb2f99b2d8b?w=400', 0.2),
(N'Leg Raises',           N'Core',     N'Bài bụng dưới hiệu quả.',                                           3, N'Bụng dưới',                N'Nằm ngửa, nâng hai chân lên 90 độ rồi hạ xuống.',                                          N'https://images.unsplash.com/photo-1571019613454-1cb2f99b2d8b?w=400', 0.3),
(N'Russian Twist',        N'Core',     N'Tăng cơ chéo bụng.',                                               3, N'Cơ chéo bụng',            N'Ngồi nghiêng người, xoay thân sang hai bên.',                                              N'https://images.unsplash.com/photo-1599058917212-d750089bc07e?w=400', 0.25),
(N'Pull-up',              N'Push-up',  N'Bài tập lưng và tay trước.',                                       5, N'Lưng, Tay trước',          N'Treo người trên xà, kéo cằm qua xà.',                                                       N'https://images.unsplash.com/photo-1598266663439-2056e6900339?w=400', 0.7),
(N'Calf Raises',          N'Squat',    N'Tăng cơ bắp chân.',                                                 1, N'Bắp chân',                N'Đứng thẳng, nhón mũi chân lên cao rồi hạ xuống.',                                          N'https://images.unsplash.com/photo-1598971639058-fab3c3109a00?w=400', 0.15),
(N'Bicycle Crunches',     N'Core',     N'Bài bụng kết hợp xoay.',                                           3, N'Cơ chéo, Bụng',           N'Nằm ngửa, đạp xe trên không và chạm khuỷu tay với đầu gối đối diện.',                       N'https://images.unsplash.com/photo-1554344728-77cf90d9ed26?w=400', 0.3),
(N'High Knees',           N'Cardio',   N'Chạy tại chỗ với gối cao.',                                         2, N'Cardio, Đùi',             N'Chạy tại chỗ, nâng gối lên ngang hông.',                                                   N'https://images.unsplash.com/photo-1517836357463-d25dfeac3438?w=400', 0.3),
(N'Wall Sit',             N'Squat',    N'Giữ tĩnh tựa lưng vào tường.',                                     2, N'Đùi trước',               N'Tựa lưng vào tường, hạ thấp đến tư thế ngồi giữ 30-60s.',                                  N'https://images.unsplash.com/photo-1605296867724-fa87a8ef53fd?w=400', 0.08);
GO

-- ============================================================================
-- PRODUCTS (20+ sản phẩm)
-- ============================================================================
INSERT INTO Products (Name, Category, Price, OriginalPrice, StockQty, Description, ImageURL) VALUES
(N'Whey Protein Vàng 2kg',           N'Thực phẩm', 1290000, 1490000, 50, N'Whey protein cao cấp, 24g protein/serving, hương sô-cô-la.',          N'https://images.unsplash.com/photo-1593095948071-474c5cc2989d?w=400'),
(N'BCAA Energy 30 gói',              N'Thực phẩm',  650000,  790000, 80, N'BCAA bổ sung tăng cơ, phục hồi nhanh.',                                  N'https://images.unsplash.com/photo-1579722821273-0f6c1b5d0c6a?w=400'),
(N'Pre-Workout C4 60 lần',           N'Thực phẩm',  890000,  990000, 35, N'Tăng năng lượng, sức bền cho buổi tập.',                                 N'https://images.unsplash.com/photo-1599058917765-a780eda07a3e?w=400'),
(N'Creatine Monohydrate 500g',       N'Thực phẩm',  490000,  590000, 60, N'Creatine 100% nguyên chất, tăng sức mạnh.',                              N'https://images.unsplash.com/photo-1612531385446-f7e6d131e1d0?w=400'),
(N'Mass Gainer 5kg',                 N'Thực phẩm', 1590000, 1790000, 25, N'Tăng cân, tăng cơ cho người gầy.',                                       N'https://images.unsplash.com/photo-1623075687308-2bf76e0e6a7c?w=400'),
(N'Tạ tay điều chỉnh 20kg',          N'Thiết bị',  1990000, 2490000, 15, N'Cặp tạ tay điều chỉnh, tiết kiệm không gian.',                           N'https://images.unsplash.com/photo-1583500178690-f7d24c6bc1bb?w=400'),
(N'Thảm tập Yoga 6mm',               N'Thiết bị',   290000,  390000, 100, N'Thảm yoga cao su tự nhiên, chống trượt.',                                N'https://images.unsplash.com/photo-1601925260368-ae2f83cf8b7f?w=400'),
(N'Dây kháng lực 5 mức',             N'Thiết bị',   190000,  250000, 80, N'Bộ 5 dây kháng lực từ nhẹ đến nặng.',                                    N'https://images.unsplash.com/photo-1517836357463-d25dfeac3438?w=400'),
(N'Bóng tập Yoga 65cm',              N'Thiết bị',   249000,  299000, 40, N'Bóng tập yoga, pilates chống nổ.',                                       N'https://images.unsplash.com/photo-1518611012118-696072aa579a?w=400'),
(N'Xà đơn gắn cửa',                  N'Thiết bị',   349000,  449000, 25, N'Xà đơn gắn khung cửa, chịu tải 150kg.',                                  N'https://images.unsplash.com/photo-1599058917765-a780eda07a3e?w=400'),
(N'Con lăn massage cơ 33cm',         N'Thiết bị',   199000,  249000, 70, N'Foam roller massage cơ, giảm đau sau tập.',                              N'https://images.unsplash.com/photo-1571019613454-1cb2f99b2d8b?w=400'),
(N'Áo tập gym Nam',                  N'Thiết bị',   299000,  399000, 60, N'Áo thun thoáng khí, co giãn 4 chiều.',                                   N'https://images.unsplash.com/photo-1581009146145-b5ef050c2e1e?w=400'),
(N'Quần legging Nữ',                 N'Thiết bị',   349000,  450000, 55, N'Quần legging cao cấp, nâng mông.',                                       N'https://images.unsplash.com/photo-1571902943202-507ec2618e8f?w=400'),
(N'Găng tay tập gym',                N'Thiết bị',   149000,  199000, 90, N'Bảo vệ tay khi nâng tạ, có quấn cổ tay.',                                N'https://images.unsplash.com/photo-1583500178690-f7d24c6bc1bb?w=400'),
(N'Bình lắc Shaker 600ml',           N'Thiết bị',    89000,  120000, 200, N'Bình lắc whey kèm lưới khuấy, kín nước.',                                N'https://images.unsplash.com/photo-1626197031507-c17099753214?w=400'),
(N'Vitamin tổng hợp Multi 100v',     N'Thực phẩm',  450000,  550000, 70, N'Vitamin tổng hợp đa dạng, hỗ trợ phục hồi.',                            N'https://images.unsplash.com/photo-1471864190281-a93a3070b6de?w=400'),
(N'Thanh năng lượng Protein Bar',    N'Thực phẩm',   45000,   55000, 250, N'Thanh protein 20g, ăn nhẹ tiện lợi.',                                    N'https://images.unsplash.com/photo-1571212058450-04f5cdf69e29?w=400'),
(N'Đai lưng tập tạ Da',              N'Thiết bị',   590000,  790000, 30, N'Đai bảo vệ lưng khi nâng tạ nặng.',                                      N'https://images.unsplash.com/photo-1599058917765-a780eda07a3e?w=400'),
(N'Máy chạy bộ điện gấp gọn',        N'Thiết bị', 12990000,15990000,  5, N'Máy chạy bộ tại nhà, gấp gọn, 12 chương trình.',                         N'https://images.unsplash.com/photo-1571019613454-1cb2f99b2d8b?w=400'),
(N'Đồng hồ thông minh Fitness',      N'Thiết bị',  1490000, 1990000, 20, N'Đo nhịp tim, đếm bước, theo dõi giấc ngủ.',                              N'https://images.unsplash.com/photo-1551816230-ef5deaed4a26?w=400'),
(N'Glutamine 300g',                  N'Thực phẩm',  590000,  690000,  0, N'Glutamine phục hồi cơ — TẠM HẾT HÀNG.',                                  N'https://images.unsplash.com/photo-1612531385446-f7e6d131e1d0?w=400'),
(N'Omega-3 Fish Oil 90 viên',        N'Thực phẩm',  350000,  450000, 60, N'Dầu cá Omega-3 EPA + DHA, hỗ trợ tim mạch và giảm viêm khớp.',          N'https://images.unsplash.com/photo-1505751172876-fa1923c5c528?w=400'),
(N'Dây nhảy thể thao có đếm số',     N'Thiết bị',   159000,  199000, 75, N'Dây nhảy có đồng hồ đếm số lần, calo và thời gian — cardio nhanh.',     N'https://images.unsplash.com/photo-1518310383802-640c2de311b2?w=400'),
(N'Push-up Bar tay cầm gấp gọn',     N'Thiết bị',   189000,  249000, 55, N'Tay cầm chống đẩy ergonomic xoay 360°, giảm áp lực cổ tay khi tập.',   N'https://images.unsplash.com/photo-1571019614242-c5c5dee9f50b?w=400');
GO

-- ============================================================================
-- WORKOUT SESSIONS (mock 25 sessions)
-- ============================================================================
DECLARE @i INT = 0;
WHILE @i < 25
BEGIN
  INSERT INTO WorkoutSessions (UserID, ExerciseID, StartTime, EndTime, TotalReps, AvgFormScore, CaloriesBurned, Notes)
  VALUES (
    ((@i % 5) + 2),                       -- userid 2..6
    ((@i % 21) + 1),                       -- exerciseid 1..21
    DATEADD(DAY, -@i, SYSUTCDATETIME()),
    DATEADD(MINUTE, 15 + (@i % 20), DATEADD(DAY, -@i, SYSUTCDATETIME())),
    10 + (@i % 30),                        -- 10..39 reps
    65.0 + (@i % 30),                      -- 65..94
    50.0 + (@i * 3.2),
    N'Buổi tập tốt'
  );
  SET @i = @i + 1;
END
GO

-- ============================================================================
-- ORDERS (10 đơn mẫu)
-- ============================================================================
DECLARE @j INT = 0;
WHILE @j < 10
BEGIN
  INSERT INTO Orders (UserID, TotalAmount, Status, PaymentMethod, ShippingAddress, CustomerName, CustomerPhone)
  VALUES (
    ((@j % 5) + 2),
    500000 + (@j * 150000),
    CASE @j % 4 WHEN 0 THEN N'Pending' WHEN 1 THEN N'Confirmed' WHEN 2 THEN N'Shipped' ELSE N'Delivered' END,
    N'COD',
    N'123 Đường ABC, Quận 1, TP.HCM',
    N'Khách hàng số ' + CAST(@j AS NVARCHAR),
    N'0901' + RIGHT(N'000000' + CAST(@j AS NVARCHAR), 6)
  );
  SET @j = @j + 1;
END
GO

-- 20+ order items (mỗi đơn 2-3 items)
DECLARE @k INT = 1;
WHILE @k <= 10
BEGIN
  INSERT INTO OrderItems (OrderID, ProductID, Quantity, UnitPrice) VALUES
    (@k, ((@k * 2) % 21) + 1,    1 + (@k % 3), 290000 + (@k * 10000)),
    (@k, ((@k * 3) % 21) + 1,    1, 190000 + (@k * 5000));
  SET @k = @k + 1;
END
GO

-- ============================================================================
-- USER PROGRESS (30 ngày × 5 user = 150 records)
-- ============================================================================
DECLARE @u INT = 2;
WHILE @u <= 6
BEGIN
  DECLARE @d INT = 0;
  WHILE @d < 30
  BEGIN
    INSERT INTO UserProgress (UserID, RecordDate, Weight, BodyFat, TotalCalories, WorkoutCount, StreakDays)
    VALUES (
      @u,
      CAST(DATEADD(DAY, -@d, SYSUTCDATETIME()) AS DATE),
      65.0 + (@u * 1.5) + ((@d % 5) * 0.2),
      18.0 + ((@d % 4) * 0.3),
      150.0 + ((@d % 7) * 30.0),
      (@d % 3),
      (29 - @d)
    );
    SET @d = @d + 1;
  END
  SET @u = @u + 1;
END
GO

PRINT N'=== Seed data inserted successfully. ===';
SELECT N'Users'           AS Tbl, COUNT(*) AS Cnt FROM Users      UNION ALL
SELECT N'Exercises',         COUNT(*)              FROM Exercises  UNION ALL
SELECT N'Products',          COUNT(*)              FROM Products   UNION ALL
SELECT N'WorkoutSessions',   COUNT(*)              FROM WorkoutSessions UNION ALL
SELECT N'Orders',            COUNT(*)              FROM Orders     UNION ALL
SELECT N'OrderItems',        COUNT(*)              FROM OrderItems UNION ALL
SELECT N'UserProgress',      COUNT(*)              FROM UserProgress;
GO
