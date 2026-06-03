"""
Workout session service — tạo session + side-effect:
  - Insert PoseRepLogs (nếu có rep_logs) với JointAngles JSON
  - Update UserProgress (calo + workout_count + streak_days)
  - Auto-compute streak từ WorkoutSessions
"""
from __future__ import annotations

import json
from typing import Optional

from ..db.conn import get_conn, exec_sql
from ..repositories import sessions_repo, progress_repo
from ..services import streak_service
from ..logger import get_logger

log = get_logger(__name__)


def create_session(user_id: int, exercise_id: int, total_reps: int,
                   avg_form_score: float, calories_burned: float,
                   duration_minutes: Optional[float] = None,
                   notes: Optional[str] = None,
                   rep_logs: Optional[list[dict]] = None) -> dict:
    """
    Create workout session row + insert PoseRepLogs + update progress.

    Args:
        rep_logs: list[{rep_number, pose_score, joint_angles, feedback_note}]
                  optional — Giai đoạn 3, frontend gửi lên cuối session để ghi PoseRepLogs.
    """
    session_id = sessions_repo.create(
        user_id=user_id, exercise_id=exercise_id,
        total_reps=total_reps, avg_form_score=avg_form_score,
        calories_burned=calories_burned,
        duration_minutes=duration_minutes, notes=notes,
    )

    # ----- Bulk insert PoseRepLogs (Giai đoạn 3) -----
    if rep_logs:
        try:
            with get_conn() as conn:
                for rl in rep_logs:
                    angles_json = json.dumps(
                        rl.get("joint_angles") or {}, ensure_ascii=False, default=str,
                    )
                    exec_sql(conn,
                        "INSERT INTO PoseRepLogs "
                        "(SessionID, RepNumber, PoseScore, JointAngles, FeedbackNote) "
                        "VALUES (?, ?, ?, ?, ?)",
                        (session_id,
                         rl.get("rep_number", 0),
                         float(rl.get("pose_score", 0)),
                         angles_json,
                         rl.get("feedback_note")),
                    )
            log.info("PoseRepLogs inserted",
                     extra={"session_id": session_id, "count": len(rep_logs)})
        except Exception as e:
            # Không làm fail main session insert
            log.warning("PoseRepLogs insert failed (non-fatal)",
                        extra={"err": repr(e)})

    # ----- Update progress hôm nay -----
    try:
        progress_repo.increment_today_workout(user_id, calories_burned)
    except Exception as e:
        log.warning("Update progress failed (non-fatal)",
                    extra={"user_id": user_id, "err": repr(e)})

    # ----- Compute + cập nhật streak (Giai đoạn 3) -----
    try:
        streak = streak_service.compute_streak(user_id)
        progress_repo.upsert_today(user_id, streak_days=streak)
    except Exception as e:
        log.warning("Compute streak failed (non-fatal)",
                    extra={"user_id": user_id, "err": repr(e)})
        streak = 0

    log.info("Session created",
             extra={"session_id": session_id, "user_id": user_id,
                    "reps": total_reps, "streak": streak})
    return {"session_id": session_id, "streak_days": streak}
