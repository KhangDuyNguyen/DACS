"""
Audit log service — ghi lại mọi action quan trọng.

Best-effort: nếu insert fail (DB full / table missing), chỉ log warning, KHÔNG raise.
Mục tiêu: không bao giờ làm crash request chính chỉ vì audit fail.

Action conventions:
    login_success / login_failed
    register
    change_password / forgot_password_request / forgot_password_verify
    admin_create_product / admin_update_product / admin_delete_product
    admin_update_order_status
    profile_update
"""
from __future__ import annotations

import json
import logging
from typing import Any

from fastapi import Request

from ..db.conn import get_conn, exec_sql

log = logging.getLogger("posefit.audit")


def log_action(
    action: str,
    *,
    user_id: int | None = None,
    target_type: str | None = None,
    target_id: int | None = None,
    request: Request | None = None,
    detail: dict[str, Any] | None = None,
) -> None:
    """
    Insert 1 row vào AuditLogs. Best-effort, không raise.
    """
    try:
        ip = _client_ip(request) if request else None
        ua = (request.headers.get("user-agent", "")[:500] if request else None)
        detail_json = json.dumps(detail, ensure_ascii=False) if detail else None
        with get_conn() as conn:
            exec_sql(
                conn,
                """
                INSERT INTO AuditLogs (UserID, Action, TargetType, TargetID, IPAddress, UserAgent, Detail)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (user_id, action, target_type, target_id, ip, ua, detail_json),
            )
    except Exception as e:
        # Audit log không bao giờ làm fail request chính
        log.warning("Audit log failed action=%s err=%r", action, e)


def _client_ip(request: Request) -> str | None:
    """
    Lấy IP từ X-Forwarded-For (qua proxy/CDN) hoặc trực tiếp client.host.
    """
    if not request:
        return None
    fwd = request.headers.get("x-forwarded-for") or request.headers.get("x-real-ip")
    if fwd:
        return fwd.split(",")[0].strip()[:64]
    if request.client:
        return request.client.host[:64]
    return None
