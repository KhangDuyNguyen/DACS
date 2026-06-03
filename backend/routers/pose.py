"""
Pose analysis — REST `/analyze` + WebSocket `/ws/pose` (Giai đoạn 4).

WS giảm latency từ ~250ms (REST polling 200ms + decode + return) xuống ~50-80ms.
Auth qua HMAC stream-token (vì browser <ws> không gửi được Bearer header).
REST giữ làm fallback khi browser cũ hoặc WS bị firewall block.
"""
from fastapi import APIRouter, Depends, HTTPException, Query, WebSocket, WebSocketDisconnect

from ..auth.deps import get_current_user
from ..auth.jwt_handler import create_stream_token, verify_stream_token
from ..schemas.models import PoseFrameIn, ApiResponse
from ..services.pose_service import analyze_frame
from ..services.pose.counters import SUPPORTED_EXERCISES
from ..logger import get_logger
from .. import config

router = APIRouter(prefix="/api/pose", tags=["pose"])
log = get_logger(__name__)


# ============================================================================
# REST — analyze single frame (fallback + tests)
# ============================================================================
@router.post("/analyze", response_model=ApiResponse)
def analyze(payload: PoseFrameIn):
    if not payload.frame or len(payload.frame) < 100:
        raise HTTPException(422, "Frame rỗng hoặc quá ngắn")
    try:
        result = analyze_frame(payload.frame, payload.exercise, payload.state or {})
    except ValueError as e:
        raise HTTPException(422, str(e))
    return ApiResponse(success=True, data=result)


@router.get("/exercises", response_model=ApiResponse)
def list_supported_exercises():
    """Liệt kê các bài AI counter đã hỗ trợ."""
    return ApiResponse(success=True, data={"exercises": SUPPORTED_EXERCISES})


# ============================================================================
# WS token — frontend gọi REST trước khi mở WebSocket (auth)
# ============================================================================
@router.get("/ws-token", response_model=ApiResponse)
def ws_token(current=Depends(get_current_user)):
    """Trả HMAC token TTL ngắn để mở WS connection."""
    tok = create_stream_token(current["user_id"], ttl_seconds=600)  # 10 phút
    return ApiResponse(success=True, data={
        "token": tok,
        "ttl_seconds": 600,
    })


# ============================================================================
# WebSocket — bidirectional pose analysis stream
# ============================================================================
@router.websocket("/ws")
async def pose_websocket(websocket: WebSocket,
                         token: str = Query(..., min_length=10),
                         exercise: str = Query("squat")):
    """
    Protocol:
        Client → server (text): base64 jpeg frame
        Server → client (json): analyze_frame() result

    Close codes:
        4401 — token invalid/expired
        4400 — bad frame data
    """
    user_id = verify_stream_token(token)
    if user_id is None:
        await websocket.close(code=4401, reason="Invalid stream token")
        return

    await websocket.accept()
    log.info("Pose WS connected", extra={"user_id": user_id, "exercise": exercise})

    state: dict = {}
    frame_count = 0

    try:
        while True:
            # Client gửi base64 frame
            frame_b64 = await websocket.receive_text()
            frame_count += 1

            if not frame_b64 or len(frame_b64) < 100:
                await websocket.send_json({
                    "error": "Frame rỗng hoặc quá ngắn",
                    "frame_count": frame_count,
                })
                continue

            try:
                result = analyze_frame(frame_b64, exercise, state)
                state = result["state"]
                await websocket.send_json(result)
            except ValueError as e:
                await websocket.send_json({"error": str(e)})
            except Exception as e:
                log.warning("Pose WS analyze error",
                            extra={"err": repr(e), "user_id": user_id})
                await websocket.send_json({"error": "Phân tích frame thất bại"})

    except WebSocketDisconnect:
        log.info("Pose WS disconnected",
                 extra={"user_id": user_id, "frames": frame_count})
