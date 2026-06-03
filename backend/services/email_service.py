"""
Email service — gửi OTP qua console (dev/test) hoặc SMTP (production).

Mode auto detect từ `config.EMAIL_MODE`:
    console  - log OTP ra stdout, return OTP trong response (chỉ khi không phải prod)
    smtp     - aiosmtplib gửi qua SMTP server (yêu cầu SMTP_HOST/USER/PASS)

Production BẮT BUỘC dùng smtp + POSEFIT_ENV=production để OTP không bị leak qua API.
"""
from __future__ import annotations

import logging
from .. import config

log = logging.getLogger("posefit.email")


def send_otp_email(to_email: str, otp: str, full_name: str | None = None) -> bool:
    """
    Gửi OTP đến email. Trả True nếu gửi thành công (hoặc console mode).
    Best-effort — không raise nếu fail (đã log error).
    """
    if config.EMAIL_MODE == "console":
        return _send_console(to_email, otp, full_name)
    if config.EMAIL_MODE == "smtp":
        return _send_smtp(to_email, otp, full_name)
    log.warning("Unknown EMAIL_MODE=%s, falling back to console", config.EMAIL_MODE)
    return _send_console(to_email, otp, full_name)


def _send_console(to_email: str, otp: str, full_name: str | None) -> bool:
    """Log OTP qua logger — chỉ dùng cho dev/test."""
    log.info(
        "OTP sent (console)",
        extra={
            "to": to_email,
            "user_name": full_name or "(no name)",
            "otp": otp,
            "ttl_minutes": config.OTP_TTL_MINUTES,
        },
    )
    return True


def _send_smtp(to_email: str, otp: str, full_name: str | None) -> bool:
    """Gửi qua SMTP — chỉ chạy được nếu cài aiosmtplib + có config."""
    if not config.SMTP_HOST:
        log.error("SMTP mode chosen nhưng POSEFIT_SMTP_HOST chưa set")
        return False

    try:
        # Lazy import để aiosmtplib là optional
        import smtplib
        from email.mime.text import MIMEText
        from email.utils import formatdate
    except ImportError:
        log.exception("Missing email modules")
        return False

    body = (
        f"Xin chào {full_name or to_email},\n\n"
        f"Bạn đã yêu cầu đặt lại mật khẩu cho tài khoản PoseFit.\n"
        f"Mã xác thực (OTP) của bạn là: {otp}\n\n"
        f"Mã sẽ hết hạn sau {config.OTP_TTL_MINUTES} phút.\n"
        f"Nếu bạn không yêu cầu việc này, hãy bỏ qua email và đổi mật khẩu ngay khi có thể.\n\n"
        f"-- PoseFit Team"
    )
    msg = MIMEText(body, "plain", "utf-8")
    msg["Subject"] = "PoseFit — Mã xác thực đặt lại mật khẩu"
    msg["From"]    = config.SMTP_FROM
    msg["To"]      = to_email
    msg["Date"]    = formatdate(localtime=True)

    try:
        with smtplib.SMTP(config.SMTP_HOST, config.SMTP_PORT, timeout=10) as smtp:
            smtp.starttls()
            if config.SMTP_USER:
                smtp.login(config.SMTP_USER, config.SMTP_PASS)
            smtp.sendmail(config.SMTP_FROM, [to_email], msg.as_string())
        log.info("OTP sent (smtp) to=%s host=%s", to_email, config.SMTP_HOST)
        return True
    except Exception as e:
        log.exception("SMTP send failed: %s", e)
        return False


def is_dev_visible_otp() -> bool:
    """
    Trong dev/test, OTP được trả thẳng trong response để dễ debug.
    Production luôn ẩn.
    """
    return config.EMAIL_MODE == "console" and not config.IS_PRODUCTION
