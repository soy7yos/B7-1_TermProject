from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse

from app.auth import get_current_user
from app.db import get_chats, get_conversations, is_my_conversation, search_chats

router = APIRouter()


# 내 대화방 목록(사이드바) — 응답: [{"id", "title", "updated_at"}, ...] 마지막 질문이 최근인 방부터
@router.get("/api/me/conversations")
def my_conversations(user_id: int = Depends(get_current_user)):
    return get_conversations(user_id)


# 내 대화 기록 — 로그인한 사람(get_current_user)의 대화만 돌려준다
# 응답: [{"conversation_id", "question", "answer", "created_at"}, ...] 최신순. 정렬은 db.py가 한다(id 내림차순)
# ?conversation_id=3 → 그 방만 / ?q=단어 → 모든 방에서 검색(최대 50개) / 둘 다 없으면 내 전체 기록
# created_at은 DB 값 그대로(UTC, 2026-12-07T05:00:00Z 모양) — 화면에서 new Date()로 읽는다
@router.get("/api/me/chats")
def my_chats(conversation_id: int | None = None, q: str | None = None, user_id: int = Depends(get_current_user)):
    if conversation_id is not None and q is not None:
        # 방 안 검색은 약속에 없다 — 어느 쪽인지 서버가 추측하지 않고 알려 준다
        return JSONResponse(
            status_code=400,
            content={"error": "BAD_QUERY", "message": "conversation_id와 q는 함께 보낼 수 없어요."},
        )
    if q is not None:
        return search_chats(user_id, q)
    if conversation_id is not None and not is_my_conversation(user_id, conversation_id):
        # 없는 방과 남의 방을 똑같이 404 — 남의 방이 있다는 사실도 알려 주지 않게
        return JSONResponse(
            status_code=404,
            content={"error": "NOT_FOUND", "message": "대화방을 찾을 수 없어요."},
        )
    return get_chats(user_id, conversation_id=conversation_id)
