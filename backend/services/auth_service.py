"""
Auth service — orchestrate users_repo + password + jwt + otp + email + audit.

Routers chỉ gọi service; service raise HTTPException khi business rule fail.
"""
from __future__ import annotations

from datetime import date
from typing import Optional

from fastapi import HTTPException, Request, status

from ..auth.password import hash_password, verify_password
from ..auth.jwt_handler import create_token
from ..repositories import users_repo, progress_repo
from ..services import otp_service, email_service, audit_service
from ..logger import get_logger

log = get_logger(__name__)


# ============================================================================
# DTO builder — single source of truth cho user shape trong response
# ============================================================================
def user_dto(row: dict) -> dict:
    """Convert Users row → response dict (snake_case + ẩn PasswordHash)."""
    return {
        "user_id":   row["UserID"],
        "username":  row["Username"],
        "email":     row["Email"],
        "role":      row["Role"],
        "full_name": row.get("FullName"),
        "avatar_url": row.get("AvatarURL"),
    }


# ============================================================================
# REGISTER
# ============================================================================
def register_user(username: str, email: str, password: str,
                  full_name: Optional[str], request: Request) -> dict:
    if users_repo.find_by_email(email):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, detail="Email đã tồn tại")
    if users_repo.find_by_username(username):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, detail="Username đã tồn tại")

    uid = users_repo.create(username, email, hash_password(password), full_name)
    token = create_token(uid, username, "User")

    audit_service.log_action(
        "register", user_id=uid, target_type="user", target_id=uid,
        request=request, detail={"email": email},
    )
    log.info("User registered", extra={"user_id": uid, "email": email})

    return {
        "token": token,
        "user": {
            "user_id": uid, "username": username, "email": email,
            "role": "User", "full_name": full_name or username,
        },
    }


# ============================================================================
# LOGIN
# ============================================================================
def authenticate(email: str, password: str, request: Request) -> dict:
    user = users_repo.find_active_by_email(email)
    if not user or not verify_password(password, user["PasswordHash"]):
        audit_service.log_action(
            "login_failed", request=request,
            detail={"email": email, "reason": "bad_credentials"},
        )
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED,
            detail="Email hoặc mật khẩu không đúng",
        )

    users_repo.set_last_login(user["UserID"])
    token = create_token(user["UserID"], user["Username"], user["Role"])

    audit_service.log_action("login_success", user_id=user["UserID"], request=request)
    log.info("User login", extra={"user_id": user["UserID"], "email": email})

    return {"token": token, "user": user_dto(user)}


# ============================================================================
# CHANGE PASSWORD
# ============================================================================
def change_password(user_id: int, current_password: str, new_password: str,
                    request: Request) -> int:
    user = users_repo.find_by_id(user_id)
    if not user or not verify_password(current_password, user["PasswordHash"]):
        audit_service.log_action(
            "change_password_failed", user_id=user_id, request=request,
            detail={"reason": "wrong_current"},
        )
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST, detail="Mật khẩu hiện tại không đúng",
        )
    if current_password == new_password:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            detail="Mật khẩu mới không được trùng mật khẩu cũ",
        )

    users_repo.update_password(user_id, hash_password(new_password))
    audit_service.log_action("change_password", user_id=user_id, request=request)
    log.info("Password changed", extra={"user_id": user_id})
    return user_id


# ============================================================================
# FORGOT PASSWORD — 2 step
# ============================================================================
def request_otp(email: str, request: Request) -> dict:
    """Bước 1: tạo OTP + gửi email. Trả {'sent': True} luôn (chống user enum)."""
    user = users_repo.find_active_by_email(email)
    response_data: dict = {"sent": True}

    if user:
        ip = audit_service._client_ip(request)
        otp = otp_service.issue_token(user["UserID"], ip_address=ip)
        email_service.send_otp_email(email, otp, user.get("FullName"))

        if email_service.is_dev_visible_otp():
            response_data["dev_otp"] = otp

        audit_service.log_action(
            "forgot_password_request", user_id=user["UserID"],
            request=request, detail={"email": email},
        )
        log.info("OTP issued", extra={"user_id": user["UserID"], "email": email})

    return response_data


def verify_otp_and_reset(email: str, otp: str, new_password: str,
                         request: Request) -> int:
    """Bước 2: verify OTP + đổi mật khẩu."""
    user = users_repo.find_active_by_email(email)
    if not user:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            detail="OTP không hợp lệ hoặc đã hết hạn",
        )

    if not otp_service.verify_otp(user["UserID"], otp):
        audit_service.log_action(
            "forgot_password_verify_failed", user_id=user["UserID"], request=request,
        )
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            detail="OTP không hợp lệ hoặc đã hết hạn",
        )

    users_repo.update_password(user["UserID"], hash_password(new_password))
    audit_service.log_action(
        "forgot_password_verify_success", user_id=user["UserID"], request=request,
    )
    log.info("Password reset via OTP", extra={"user_id": user["UserID"]})
    return user["UserID"]


# ============================================================================
# PROFILE
# ============================================================================
def get_profile_with_progress(user_id: int) -> dict:
    """
    Trả profile + LatestWeight/BodyFat/RecordDate cho /me.

    Giai đoạn 3: ưu tiên `Users.CurrentWeight` (cache), fallback subquery
    `UserProgress` cho BodyFat + RecordDate (vẫn cần để show ngày cập nhật).
    """
    u = users_repo.get_profile(user_id)
    if not u:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="User không tồn tại")

    # CurrentWeight có sẵn trong row (Giai đoạn 3)
    u["LatestWeight"] = u.get("CurrentWeight")

    # BodyFat + RecordDate vẫn lấy từ UserProgress (chưa cache)
    latest = users_repo.get_latest_weight(user_id)
    if latest:
        # Backfill LatestWeight nếu cache rỗng (vd. account cũ chưa migrate)
        if u["LatestWeight"] is None:
            u["LatestWeight"] = latest.get("Weight")
        u["LatestBodyFat"] = latest.get("BodyFat")
        u["LatestRecordDate"] = latest.get("RecordDate")
    return u


def update_profile(user_id: int, full_name: Optional[str] = None,
                   avatar_url: Optional[str] = None, height: Optional[float] = None,
                   weight: Optional[float] = None, date_of_birth: Optional[str] = None,
                   gender: Optional[str] = None, request: Request = None) -> dict:
    fields: dict = {}
    if full_name is not None:    fields["FullName"]    = full_name
    if avatar_url is not None:   fields["AvatarURL"]   = avatar_url
    if height is not None:       fields["Height"]      = height
    if date_of_birth is not None:fields["DateOfBirth"] = date_of_birth
    if gender is not None:       fields["Gender"]      = gender

    if fields:
        users_repo.update_profile_fields(user_id, fields)

    if weight is not None:
        progress_repo.upsert_today(user_id, weight=weight)

    if request:
        audit_service.log_action(
            "profile_update", user_id=user_id, target_type="user",
            target_id=user_id, request=request,
            detail={"fields": list(fields.keys())},
        )

    # Return updated row (subset shown in response)
    from ..db.conn import get_conn, q_one
    with get_conn() as conn:
        return q_one(conn,
            "SELECT UserID, Username, Email, Role, FullName, AvatarURL, "
            "Height, Gender, DateOfBirth FROM Users WHERE UserID=?",
            (user_id,))
