"""Auth endpoints tests — Giai đoạn 1: password policy strict + OTP 2-step."""


# ============================================================================
# REGISTER
# ============================================================================
def test_register_success(client):
    r = client.post("/api/auth/register", json={
        "username": "newuser1", "email": "newuser1@test.com",
        "password": "Pass@1234", "full_name": "New User",
    })
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["success"] is True
    assert "token" in body["data"]
    assert body["data"]["user"]["email"] == "newuser1@test.com"
    assert body["data"]["user"]["role"] == "User"


def test_register_duplicate_email(client):
    # admin@posefit.vn đã tồn tại trong seed
    r = client.post("/api/auth/register", json={
        "username": "dupemail", "email": "admin@posefit.vn",
        "password": "Pass@1234", "full_name": "Dup",
    })
    assert r.status_code == 400
    assert r.json()["success"] is False
    assert "tồn tại" in r.json()["message"].lower()


def test_register_weak_password_short(client):
    r = client.post("/api/auth/register", json={
        "username": "weakpw", "email": "weakpw@test.com",
        "password": "12345",  # quá ngắn
    })
    assert r.status_code == 422


def test_register_password_only_letters(client):
    r = client.post("/api/auth/register", json={
        "username": "alphapw", "email": "alphapw@test.com",
        "password": "abcdefgh",  # đủ 8 ký tự nhưng thiếu số + special
    })
    assert r.status_code == 422


def test_register_password_no_special(client):
    """Giai đoạn 1 — siết policy: không có ký tự đặc biệt cũng reject."""
    r = client.post("/api/auth/register", json={
        "username": "nospecpw", "email": "nospec@test.com",
        "password": "Password1",  # không có @, !, # ...
    })
    assert r.status_code == 422


def test_register_password_no_uppercase(client):
    r = client.post("/api/auth/register", json={
        "username": "noupper", "email": "noupper@test.com",
        "password": "password@1",  # đủ thường + số + special, thiếu HOA
    })
    assert r.status_code == 422


# ============================================================================
# LOGIN
# ============================================================================
def test_login_success(client):
    r = client.post("/api/auth/login", json={"email": "vana@example.com", "password": "User@123"})
    assert r.status_code == 200
    body = r.json()
    assert body["success"] is True
    assert body["data"]["user"]["email"] == "vana@example.com"
    assert body["data"]["user"]["role"] == "User"


def test_login_wrong_password(client):
    r = client.post("/api/auth/login", json={"email": "vana@example.com", "password": "WRONG@123"})
    assert r.status_code == 401
    assert r.json()["success"] is False


def test_login_unknown_email(client):
    r = client.post("/api/auth/login", json={"email": "nonexistent@example.com", "password": "Whatever@1"})
    assert r.status_code == 401


def test_me_with_token(client, user_headers):
    r = client.get("/api/auth/me", headers=user_headers)
    assert r.status_code == 200
    assert r.json()["data"]["Email"] == "vana@example.com"


def test_me_without_token(client):
    r = client.get("/api/auth/me")
    assert r.status_code == 401
    assert r.json()["success"] is False


def test_me_with_invalid_token(client):
    r = client.get("/api/auth/me", headers={"Authorization": "Bearer not-a-real-token"})
    assert r.status_code == 401


# ============================================================================
# FORGOT PASSWORD — Giai đoạn 1: 2-step OTP flow
# ============================================================================
def test_forgot_password_request_existing_email(client):
    """Bước 1: gửi email tồn tại → response trả dev_otp (vì test mode = console)."""
    r = client.post("/api/auth/forgot-password/request", json={
        "email": "thib@example.com",
    })
    assert r.status_code == 200
    body = r.json()
    assert body["success"] is True
    assert "sent" in body["data"]
    # Trong test mode (POSEFIT_ENV != production + EMAIL_MODE=console) trả OTP để test
    assert "dev_otp" in body["data"]
    assert len(body["data"]["dev_otp"]) == 6
    assert body["data"]["dev_otp"].isdigit()


def test_forgot_password_request_unknown_email(client):
    """Email không tồn tại — response giống thật để chống user enumeration, không có dev_otp."""
    r = client.post("/api/auth/forgot-password/request", json={
        "email": "nobody@example.com",
    })
    assert r.status_code == 200
    body = r.json()
    assert body["success"] is True
    assert "dev_otp" not in body["data"]


def test_forgot_password_full_flow(client):
    """End-to-end: request OTP → verify OTP + new_password → login bằng pw mới."""
    # Bước 1
    r1 = client.post("/api/auth/forgot-password/request", json={
        "email": "hoangc@example.com",
    })
    assert r1.status_code == 200
    otp = r1.json()["data"]["dev_otp"]
    assert otp

    # Bước 2 — verify OTP + đặt mật khẩu mới
    r2 = client.post("/api/auth/forgot-password/verify", json={
        "email": "hoangc@example.com", "otp": otp, "new_password": "NewPass@2024",
    })
    assert r2.status_code == 200
    assert r2.json()["success"] is True

    # Mật khẩu cũ không còn dùng được
    r_old = client.post("/api/auth/login", json={
        "email": "hoangc@example.com", "password": "User@123",
    })
    assert r_old.status_code == 401

    # Mật khẩu mới đăng nhập OK
    r_new = client.post("/api/auth/login", json={
        "email": "hoangc@example.com", "password": "NewPass@2024",
    })
    assert r_new.status_code == 200
    assert "token" in r_new.json()["data"]


def test_forgot_password_verify_wrong_otp(client):
    """OTP sai → 400, KHÔNG đổi mật khẩu."""
    # Request một OTP cho thid@
    client.post("/api/auth/forgot-password/request", json={"email": "thid@example.com"})

    # Verify với OTP sai
    r = client.post("/api/auth/forgot-password/verify", json={
        "email": "thid@example.com", "otp": "000000", "new_password": "Hacked@123",
    })
    assert r.status_code == 400
    msg = r.json()["message"].lower()
    assert "otp" in msg or "hết hạn" in msg

    # Login bằng pw cũ vẫn OK
    r_login = client.post("/api/auth/login", json={
        "email": "thid@example.com", "password": "User@123",
    })
    assert r_login.status_code == 200


def test_forgot_password_verify_unknown_email(client):
    r = client.post("/api/auth/forgot-password/verify", json={
        "email": "ghost@example.com", "otp": "123456", "new_password": "Whatever@1",
    })
    assert r.status_code == 400


def test_forgot_password_verify_weak_password(client):
    """Mật khẩu mới yếu → 422 từ Pydantic validator."""
    r = client.post("/api/auth/forgot-password/verify", json={
        "email": "vana@example.com", "otp": "123456", "new_password": "abc",
    })
    assert r.status_code == 422


def test_forgot_password_otp_one_time_use(client):
    """OTP đã verify thành công thì không dùng lại được lần 2."""
    # Setup
    r1 = client.post("/api/auth/forgot-password/request", json={"email": "minh@example.com"})
    otp = r1.json()["data"]["dev_otp"]

    # Lần 1 — OK
    r2 = client.post("/api/auth/forgot-password/verify", json={
        "email": "minh@example.com", "otp": otp, "new_password": "Once@2024",
    })
    assert r2.status_code == 200

    # Lần 2 cùng OTP — fail (đã marked used)
    r3 = client.post("/api/auth/forgot-password/verify", json={
        "email": "minh@example.com", "otp": otp, "new_password": "Twice@2024",
    })
    assert r3.status_code == 400


# ---------------------------------------------------------------------------
# Change password (yêu cầu auth + verify mật khẩu cũ)
# ---------------------------------------------------------------------------
def test_change_password_success(client, user_headers):
    r = client.post("/api/auth/change-password", headers=user_headers, json={
        "current_password": "User@123", "new_password": "FreshPwd@1",
    })
    assert r.status_code == 200
    # Login bằng pw mới
    r2 = client.post("/api/auth/login", json={"email": "vana@example.com", "password": "FreshPwd@1"})
    assert r2.status_code == 200


def test_change_password_wrong_current(client, user_headers):
    r = client.post("/api/auth/change-password", headers=user_headers, json={
        "current_password": "WrongPwd@1", "new_password": "Good@1234",
    })
    assert r.status_code == 400
    assert "hiện tại" in r.json()["message"].lower()


def test_change_password_same_new(client, user_headers):
    """Sau test_change_password_success thì pw hiện tại đang là FreshPwd@1."""
    r = client.post("/api/auth/change-password", headers=user_headers, json={
        "current_password": "FreshPwd@1", "new_password": "FreshPwd@1",
    })
    assert r.status_code == 400


def test_change_password_unauthorized(client):
    r = client.post("/api/auth/change-password", json={
        "current_password": "Foo@1234", "new_password": "Bar@4567",
    })
    assert r.status_code == 401


# ---------------------------------------------------------------------------
# Update profile
# ---------------------------------------------------------------------------
def test_update_profile_full(client, user_headers):
    r = client.put("/api/auth/profile", headers=user_headers, json={
        "full_name": "Tên Mới", "height": 175.0, "weight": 68.5,
        "gender": "Male", "date_of_birth": "1995-06-15",
    })
    assert r.status_code == 200
    assert r.json()["data"]["FullName"] == "Tên Mới"
    assert r.json()["data"]["Height"] == 175.0
    assert r.json()["data"]["Gender"] == "Male"

    # /me reflect cập nhật + LatestWeight từ UserProgress
    me = client.get("/api/auth/me", headers=user_headers).json()["data"]
    assert me["FullName"] == "Tên Mới"
    assert me["LatestWeight"] == 68.5


def test_update_profile_partial(client, user_headers):
    r = client.put("/api/auth/profile", headers=user_headers, json={"full_name": "Chỉ tên"})
    assert r.status_code == 200
    assert r.json()["data"]["FullName"] == "Chỉ tên"


def test_update_profile_invalid_height(client, user_headers):
    r = client.put("/api/auth/profile", headers=user_headers, json={"height": 10})  # < 50
    assert r.status_code == 422


def test_update_profile_invalid_gender(client, user_headers):
    r = client.put("/api/auth/profile", headers=user_headers, json={"gender": "Sai"})
    assert r.status_code == 422


def test_update_profile_unauthorized(client):
    r = client.put("/api/auth/profile", json={"full_name": "Hacker"})
    assert r.status_code == 401
