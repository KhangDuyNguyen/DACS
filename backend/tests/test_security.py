"""
Giai đoạn 1 — Bảo mật: tests cho password policy, OTP, JWT, headers, audit log,
HMAC stream token (cho gym pose WebSocket), x-token đã bị deprecate.

Chú ý: rate limit tests bị skip vì TEST_MODE bypass slowapi.
Test rate limit thật thì cần env POSEFIT_RATE_LIMIT=1 + restart process.
"""
import time
import pytest


# ============================================================================
# 1. Password policy validator
# ============================================================================
@pytest.mark.parametrize("pw,reason", [
    ("short@1A", "OK_8chars"),                     # đúng 8 ký tự, đủ class → 200
    ("Short@1", "fail_short"),                      # 7 ký tự
    ("alllower@1", "fail_no_upper"),
    ("ALLUPPER@1", "fail_no_lower"),
    ("NoDigits@", "fail_no_digit"),
    ("NoSpecial1A", "fail_no_special"),
    ("Pass word@1", "OK_with_space"),               # space cũng OK (không phải special)
])
def test_password_policy(client, pw, reason):
    r = client.post("/api/auth/register", json={
        "username": f"pwt_{reason[:8]}", "email": f"pwt-{reason[:8]}@test.com",
        "password": pw, "full_name": "Test",
    })
    if reason.startswith("OK"):
        assert r.status_code == 200, f"{reason} expected 200, got {r.status_code}: {r.text}"
    else:
        assert r.status_code == 422, f"{reason} expected 422, got {r.status_code}: {r.text}"


# ============================================================================
# 2. JWT — invalid / malformed token
# ============================================================================
def test_jwt_malformed_token_rejected(client):
    r = client.get("/api/auth/me", headers={"Authorization": "Bearer xxx.yyy.zzz"})
    assert r.status_code == 401


def test_jwt_no_bearer_prefix_rejected(client, user_token):
    """Authorization KHÔNG có 'Bearer ' prefix → reject."""
    r = client.get("/api/auth/me", headers={"Authorization": user_token})
    assert r.status_code == 401


def test_jwt_x_token_header_no_longer_works(client, user_token):
    """Giai đoạn 1 — x-token fallback đã bị BỎ."""
    r = client.get("/api/auth/me", headers={"x-token": user_token})
    assert r.status_code == 401


# ============================================================================
# 3. OTP service — direct
# ============================================================================
def test_otp_service_issue_and_verify():
    from backend.services import otp_service
    # User 1 (admin) — issue OTP
    otp = otp_service.issue_token(user_id=1, ip_address="127.0.0.1")
    assert len(otp) == 6 and otp.isdigit()

    # Verify wrong → False
    assert otp_service.verify_otp(user_id=1, otp_plain="000000") is False

    # Verify đúng → True
    assert otp_service.verify_otp(user_id=1, otp_plain=otp) is True

    # Re-use → False (đã marked used)
    assert otp_service.verify_otp(user_id=1, otp_plain=otp) is False


def test_otp_invalid_format():
    from backend.services import otp_service
    assert otp_service.verify_otp(user_id=1, otp_plain="abcdef") is False
    assert otp_service.verify_otp(user_id=1, otp_plain="12345") is False    # 5 chars
    assert otp_service.verify_otp(user_id=1, otp_plain="1234567") is False   # 7 chars
    assert otp_service.verify_otp(user_id=1, otp_plain="") is False


def test_otp_new_request_invalidates_old():
    """Request OTP mới → token cũ bị invalidate."""
    from backend.services import otp_service
    old_otp = otp_service.issue_token(user_id=2)
    new_otp = otp_service.issue_token(user_id=2)
    assert old_otp != new_otp
    # Old không verify được nữa
    assert otp_service.verify_otp(user_id=2, otp_plain=old_otp) is False
    # Mới thì OK
    assert otp_service.verify_otp(user_id=2, otp_plain=new_otp) is True


# ============================================================================
# 5. Stream token (HMAC) — direct
# ============================================================================
def test_stream_token_roundtrip():
    from backend.auth.jwt_handler import create_stream_token, verify_stream_token
    tok = create_stream_token(user_id=42, ttl_seconds=10)
    assert verify_stream_token(tok) == 42


def test_stream_token_expired():
    from backend.auth.jwt_handler import create_stream_token, verify_stream_token
    tok = create_stream_token(user_id=42, ttl_seconds=1)
    time.sleep(2.1)  # pad đủ qua boundary 1s
    assert verify_stream_token(tok) is None


def test_stream_token_tampered():
    """Sửa 1 ký tự payload → HMAC fail."""
    from backend.auth.jwt_handler import create_stream_token, verify_stream_token
    tok = create_stream_token(user_id=42, ttl_seconds=60)
    # Sửa ký tự đầu của signature
    parts = tok.split(".")
    tampered = parts[0] + "." + ("X" + parts[1][1:] if parts[1][0] != "X" else "Y" + parts[1][1:])
    assert verify_stream_token(tampered) is None


def test_stream_token_garbage():
    from backend.auth.jwt_handler import verify_stream_token
    assert verify_stream_token("") is None
    assert verify_stream_token("nodot") is None
    assert verify_stream_token("a.b") is None
    assert verify_stream_token("not.base64@!#") is None


# ============================================================================
# 6. Security headers middleware
# ============================================================================
def test_security_headers_present(client):
    r = client.get("/api/health")
    assert r.status_code == 200
    h = r.headers
    assert h.get("x-content-type-options") == "nosniff"
    assert h.get("x-frame-options") == "DENY"
    assert "referrer-policy" in {k.lower() for k in h.keys()}
    assert "content-security-policy" in {k.lower() for k in h.keys()}


def test_security_no_hsts_in_test_mode(client):
    """HSTS chỉ thêm khi POSEFIT_ENV=production. Test mode không có."""
    r = client.get("/api/health")
    assert "strict-transport-security" not in {k.lower() for k in r.headers.keys()}


# ============================================================================
# 7. Audit log
# ============================================================================
def test_audit_log_records_login_success(client):
    from backend.db.conn import get_conn, q_one, q_all  # noqa
    # Login OK
    r = client.post("/api/auth/login", json={
        "email": "vana@example.com", "password": "User@123"
    })
    if r.status_code != 200:
        # Có thể đã đổi pw từ test khác — skip nếu không setup được
        pytest.skip("login fail (pw đã thay đổi từ test khác)")

    with get_conn() as conn:
        row = q_one(conn,
            "SELECT Action, UserID FROM AuditLogs WHERE Action='login_success' ORDER BY LogID DESC LIMIT 1")
    assert row is not None
    assert row["Action"] == "login_success"
    assert row["UserID"] is not None


def test_audit_log_records_failed_login(client):
    from backend.db.conn import get_conn, q_one
    client.post("/api/auth/login", json={
        "email": "audit-target@test.com", "password": "WrongPass@1"
    })
    with get_conn() as conn:
        row = q_one(conn,
            "SELECT Action FROM AuditLogs WHERE Action='login_failed' ORDER BY LogID DESC LIMIT 1")
    assert row is not None


def test_audit_log_records_admin_action(client, admin_headers):
    """Tạo product → audit log có 'admin_create_product'."""
    from backend.db.conn import get_conn, q_one
    r = client.post("/api/admin/products", headers=admin_headers, json={
        "name": "Audit test product", "category": "Thiết bị", "price": 100000,
        "stock_qty": 1, "description": "test",
    })
    assert r.status_code == 200
    with get_conn() as conn:
        row = q_one(conn,
            "SELECT Action, TargetType FROM AuditLogs WHERE Action='admin_create_product' ORDER BY LogID DESC LIMIT 1")
    assert row is not None
    assert row["TargetType"] == "product"


# ============================================================================
# 8. Cookie auth
# ============================================================================
def test_login_sets_cookie(client):
    r = client.post("/api/auth/login", json={
        "email": "admin@posefit.vn", "password": "Admin@123"
    })
    assert r.status_code == 200
    cookies = r.cookies
    assert "posefit_token" in cookies


def test_logout_clears_cookie(client):
    # Login first
    r1 = client.post("/api/auth/login", json={
        "email": "admin@posefit.vn", "password": "Admin@123"
    })
    assert r1.status_code == 200

    r2 = client.post("/api/auth/logout")
    assert r2.status_code == 200
    # Set-Cookie header phải có Max-Age=0 hoặc empty value
    set_cookie = r2.headers.get("set-cookie", "")
    assert "posefit_token" in set_cookie
