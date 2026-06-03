"""Pydantic models — request/response shapes."""
import re
from typing import Any, Optional
from pydantic import BaseModel, EmailStr, Field, field_validator


# ============================================================================
# COMMON
# ============================================================================
class ApiResponse(BaseModel):
    success: bool = True
    data: Any = None
    message: str = ""


# ============================================================================
# PASSWORD POLICY (Giai đoạn 1 — bảo mật)
# ============================================================================
# Yêu cầu: ≥ 8 ký tự, có chữ HOA, chữ thường, chữ số, ký tự đặc biệt.
# Áp dụng cho register, change-password, forgot-password verify.
_RE_UPPER   = re.compile(r"[A-Z]")
_RE_LOWER   = re.compile(r"[a-z]")
_RE_DIGIT   = re.compile(r"\d")
_RE_SPECIAL = re.compile(r"[!@#$%^&*(),.?\":{}|<>_\-+=\[\]\\/`~';]")


def _validate_strong_password(v: str) -> str:
    """Raise ValueError nếu password không đáp ứng policy."""
    if v is None:
        raise ValueError("Mật khẩu không được rỗng")
    if len(v) < 8:
        raise ValueError("Mật khẩu phải >= 8 ký tự")
    if len(v) > 72:
        raise ValueError("Mật khẩu không được quá 72 ký tự (giới hạn bcrypt)")
    if not _RE_UPPER.search(v):
        raise ValueError("Mật khẩu cần ít nhất 1 chữ HOA (A-Z)")
    if not _RE_LOWER.search(v):
        raise ValueError("Mật khẩu cần ít nhất 1 chữ thường (a-z)")
    if not _RE_DIGIT.search(v):
        raise ValueError("Mật khẩu cần ít nhất 1 chữ số (0-9)")
    if not _RE_SPECIAL.search(v):
        raise ValueError("Mật khẩu cần ít nhất 1 ký tự đặc biệt (!@#$%^&*...)")
    return v


# ============================================================================
# AUTH
# ============================================================================
class RegisterIn(BaseModel):
    username: str = Field(min_length=3, max_length=50)
    email: EmailStr
    password: str = Field(min_length=8, max_length=72)
    full_name: Optional[str] = None

    @field_validator("password")
    @classmethod
    def strong(cls, v: str) -> str:
        return _validate_strong_password(v)


class LoginIn(BaseModel):
    email: EmailStr
    password: str


# ----------------------------------------------------------------------------
# Forgot password — flow 2 bước (request OTP → verify + đặt mật khẩu mới)
# ----------------------------------------------------------------------------
class ForgotPasswordRequestIn(BaseModel):
    """Bước 1: gửi email → backend tạo OTP, gửi qua email/console."""
    email: EmailStr


class ForgotPasswordVerifyIn(BaseModel):
    """Bước 2: nhập OTP + mật khẩu mới."""
    email: EmailStr
    otp: str = Field(min_length=6, max_length=6, pattern=r"^\d{6}$")
    new_password: str = Field(min_length=8, max_length=72)

    @field_validator("new_password")
    @classmethod
    def strong(cls, v: str) -> str:
        return _validate_strong_password(v)


class ForgotPasswordIn(BaseModel):
    """LEGACY 1-step — chỉ dùng khi POSEFIT_LEGACY_FORGOT=1 (compat)."""
    email: EmailStr
    new_password: str = Field(min_length=8, max_length=72)

    @field_validator("new_password")
    @classmethod
    def strong(cls, v: str) -> str:
        return _validate_strong_password(v)


class ChangePasswordIn(BaseModel):
    current_password: str = Field(min_length=1)
    new_password: str = Field(min_length=8, max_length=72)

    @field_validator("new_password")
    @classmethod
    def strong(cls, v: str) -> str:
        return _validate_strong_password(v)


class UpdateProfileIn(BaseModel):
    full_name: Optional[str] = Field(None, max_length=100)
    avatar_url: Optional[str] = Field(None, max_length=500)
    height: Optional[float] = Field(None, ge=50, le=250)        # cm
    weight: Optional[float] = Field(None, ge=20, le=300)        # kg — lưu vào UserProgress hôm nay
    date_of_birth: Optional[str] = None                          # YYYY-MM-DD
    gender: Optional[str] = Field(None, pattern="^(Male|Female|Other)$")


# ============================================================================
# WORKOUT
# ============================================================================
class RepLogIn(BaseModel):
    """Giai đoạn 3 — log per-rep từ frontend pose session."""
    rep_number: int = Field(ge=0)
    pose_score: float = Field(ge=0, le=100)
    joint_angles: dict = Field(default_factory=dict)   # {"left_knee": 95.2, ...}
    feedback_note: Optional[str] = None


class SessionIn(BaseModel):
    exercise_id: int
    total_reps: int = Field(ge=0)
    avg_form_score: float = Field(ge=0, le=100)
    calories_burned: float = Field(ge=0)
    duration_minutes: Optional[float] = None
    notes: Optional[str] = None
    # Giai đoạn 3 — frontend collect angles mỗi rep + submit cuối session
    rep_logs: Optional[list[RepLogIn]] = None


class ProgressIn(BaseModel):
    weight: Optional[float] = None
    body_fat: Optional[float] = None
    total_calories: float = 0
    workout_count: int = 0


# ============================================================================
# POSE
# ============================================================================
class PoseFrameIn(BaseModel):
    frame: str = Field(min_length=20, description="base64 jpeg")
    exercise: str = "squat"
    state: Optional[dict] = None


# ============================================================================
# SHOP
# ============================================================================
class OrderItemIn(BaseModel):
    product_id: int
    quantity: int = Field(ge=1)


class OrderIn(BaseModel):
    items: list[OrderItemIn]
    shipping_address: str = Field(min_length=5)
    customer_name: str
    customer_phone: str
    payment_method: str = "COD"
    notes: Optional[str] = None
    coupon_code: Optional[str] = Field(None, max_length=32)   # Giai đoạn 3


class ProductIn(BaseModel):
    name: str
    category: str
    price: float = Field(gt=0)
    original_price: Optional[float] = None
    stock_qty: int = Field(ge=0)
    description: Optional[str] = None
    image_url: Optional[str] = None


class OrderStatusIn(BaseModel):
    status: str


# ============================================================================
# REVIEWS / WISHLIST / COUPONS (Giai đoạn 3)
# ============================================================================
class ReviewIn(BaseModel):
    rating: int = Field(ge=1, le=5)
    comment: Optional[str] = Field(None, max_length=1000)


class CouponValidateIn(BaseModel):
    code: str = Field(min_length=1, max_length=32)
    subtotal: float = Field(ge=0)


class CouponCreateIn(BaseModel):
    """Admin tạo coupon."""
    code: str = Field(min_length=3, max_length=32, pattern=r"^[A-Za-z0-9_\-]+$")
    discount_percent: int = Field(ge=1, le=90)
    min_amount: float = Field(default=0, ge=0)
    expires_at: Optional[str] = None        # ISO datetime
    max_uses: Optional[int] = Field(default=None, ge=1)


# ============================================================================
# WORKOUT PLANS (Giai đoạn 4)
# ============================================================================
class PlanCreateIn(BaseModel):
    name: str = Field(min_length=3, max_length=200)
    description: Optional[str] = Field(None, max_length=1000)
    difficulty: int = Field(ge=1, le=5)
    duration_weeks: int = Field(ge=1, le=52)
    image_url: Optional[str] = None


class PlanExerciseIn(BaseModel):
    """Item trong WorkoutPlanExercises (admin tạo plan template)."""
    exercise_id: int
    day_of_week: int = Field(ge=1, le=7)
    sets: int = Field(default=3, ge=1, le=20)
    reps: int = Field(default=10, ge=1, le=100)
    order_index: int = Field(default=0, ge=0)


# ============================================================================
# CART — server-side sync (Giai đoạn 5)
# ============================================================================
class CartItemIn(BaseModel):
    product_id: int = Field(ge=1)
    quantity: int = Field(ge=1, le=999)


class CartSyncIn(BaseModel):
    items: list[CartItemIn] = Field(default_factory=list)


class CartItemUpdateIn(BaseModel):
    quantity: int = Field(ge=0, le=999)
