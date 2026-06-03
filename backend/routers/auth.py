"""Auth endpoints — thin router gọi auth_service."""
from fastapi import APIRouter, HTTPException, Depends, status, Request, Response

from .. import config
from ..auth.deps import get_current_user, COOKIE_NAME
from ..middleware.rate_limit import limiter
from ..services import auth_service
from ..repositories import users_repo
from ..auth.password import hash_password
from ..services import audit_service
from ..schemas.models import (
    RegisterIn, LoginIn,
    ForgotPasswordIn, ForgotPasswordRequestIn, ForgotPasswordVerifyIn,
    ChangePasswordIn, UpdateProfileIn, ApiResponse,
)

router = APIRouter(prefix="/api/auth", tags=["auth"])


# ----------------------------------------------------------------------------
# Cookie helpers (Giai đoạn 1 — chống XSS đọc token)
# ----------------------------------------------------------------------------
def _set_auth_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        key=COOKIE_NAME,
        value=token,
        max_age=config.JWT_EXPIRE_HOURS * 3600,
        httponly=True,
        samesite="lax",
        secure=config.IS_PRODUCTION,
        path="/",
    )


def _clear_auth_cookie(response: Response) -> None:
    response.delete_cookie(COOKIE_NAME, path="/")


# ============================================================================
# REGISTER / LOGIN / LOGOUT
# ============================================================================
@router.post("/register", response_model=ApiResponse)
@limiter.limit("3/minute")
def register(request: Request, response: Response, payload: RegisterIn):
    data = auth_service.register_user(
        username=payload.username, email=payload.email,
        password=payload.password, full_name=payload.full_name,
        request=request,
    )
    _set_auth_cookie(response, data["token"])
    return ApiResponse(success=True, data=data, message="Đăng ký thành công")


@router.post("/login", response_model=ApiResponse)
@limiter.limit("5/minute")
def login(request: Request, response: Response, payload: LoginIn):
    data = auth_service.authenticate(
        email=payload.email, password=payload.password, request=request,
    )
    _set_auth_cookie(response, data["token"])
    return ApiResponse(success=True, data=data, message="Đăng nhập thành công")


@router.post("/logout", response_model=ApiResponse)
def logout(response: Response):
    _clear_auth_cookie(response)
    return ApiResponse(success=True, message="Đăng xuất thành công")


# ============================================================================
# FORGOT PASSWORD — 2 BƯỚC (Giai đoạn 1 OTP)
# ============================================================================
@router.post("/forgot-password/request", response_model=ApiResponse)
@limiter.limit("3/hour")
def forgot_password_request(request: Request, payload: ForgotPasswordRequestIn):
    data = auth_service.request_otp(email=payload.email, request=request)
    return ApiResponse(
        success=True, data=data,
        message="Nếu email tồn tại trong hệ thống, mã OTP đã được gửi.",
    )


@router.post("/forgot-password/verify", response_model=ApiResponse)
@limiter.limit("5/hour")
def forgot_password_verify(request: Request, payload: ForgotPasswordVerifyIn):
    user_id = auth_service.verify_otp_and_reset(
        email=payload.email, otp=payload.otp,
        new_password=payload.new_password, request=request,
    )
    return ApiResponse(
        success=True, data={"user_id": user_id},
        message="Đặt lại mật khẩu thành công — hãy đăng nhập lại",
    )


# ----------------------------------------------------------------------------
# LEGACY 1-step — chỉ enable khi POSEFIT_LEGACY_FORGOT=1
# ----------------------------------------------------------------------------
if config.LEGACY_FORGOT_ENDPOINT:
    @router.post("/forgot-password", response_model=ApiResponse, deprecated=True)
    def forgot_password_legacy(request: Request, payload: ForgotPasswordIn):
        """LEGACY — đổi mật khẩu 1 bước. Production NÊN tắt."""
        user = users_repo.find_active_by_email(payload.email)
        if not user:
            raise HTTPException(
                status.HTTP_404_NOT_FOUND, detail="Email không tồn tại trong hệ thống",
            )
        users_repo.update_password(user["UserID"], hash_password(payload.new_password))
        audit_service.log_action(
            "forgot_password_legacy", user_id=user["UserID"], request=request,
        )
        return ApiResponse(
            success=True, data={"user_id": user["UserID"]},
            message="Đổi mật khẩu thành công — hãy đăng nhập lại (LEGACY 1-step)",
        )


# ============================================================================
# ME / PROFILE / CHANGE PASSWORD
# ============================================================================
@router.get("/me", response_model=ApiResponse)
def me(current=Depends(get_current_user)):
    data = auth_service.get_profile_with_progress(current["user_id"])
    return ApiResponse(success=True, data=data)


@router.put("/profile", response_model=ApiResponse)
def update_profile(request: Request, payload: UpdateProfileIn,
                   current=Depends(get_current_user)):
    data = auth_service.update_profile(
        user_id=current["user_id"],
        full_name=payload.full_name, avatar_url=payload.avatar_url,
        height=payload.height, weight=payload.weight,
        date_of_birth=payload.date_of_birth, gender=payload.gender,
        request=request,
    )
    return ApiResponse(success=True, data=data, message="Cập nhật thành công")


@router.post("/change-password", response_model=ApiResponse)
def change_password(request: Request, payload: ChangePasswordIn,
                    current=Depends(get_current_user)):
    user_id = auth_service.change_password(
        user_id=current["user_id"],
        current_password=payload.current_password,
        new_password=payload.new_password,
        request=request,
    )
    return ApiResponse(success=True, data={"user_id": user_id}, message="Đổi mật khẩu thành công")
