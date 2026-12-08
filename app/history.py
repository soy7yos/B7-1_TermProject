from fastapi import APIRouter, Depends

from app.auth import get_current_user
from app.db import get_chats

router = APIRouter()


# 내 대화 기록 — 로그인한 사람(get_current_user)의 대화만 돌려준다
# 응답: [{"question", "answer", "created_at"}, ...] 최신순. 정렬은 get_chats가 한다(id 내림차순)
# created_at은 DB 값 그대로(UTC, 2026-12-07T05:00:00Z 모양) — 화면에서 new Date()로 읽는다
@router.get("/api/me/chats")
def my_chats(user_id: int = Depends(get_current_user)):
    return get_chats(user_id)
