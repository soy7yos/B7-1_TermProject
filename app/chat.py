from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from app.ai import AIError, ask_ai
from app.auth import get_current_user
from app.db import get_chats, save_chat

router = APIRouter()

MAX_MESSAGE_LENGTH = 1000  # 질문 최대 글자 수 — 넘으면 AI를 부르지 않고 400


class ChatRequest(BaseModel):
    message: str


# Depends로 받으면 로그인 확인이 get_current_user 한 곳에 모여, 교체할 때 이 파일은 그대로다
@router.post("/chat")
async def chat(body: ChatRequest, user_id: int = Depends(get_current_user)):
    # 입력 검증: AI를 부르기 전에 막는다 — 잘못된 질문은 AI 호출도, DB 저장도 하지 않는다
    if not body.message.strip():  # 빈 문자열·공백·줄바꿈만 있는 경우
        return JSONResponse(
            status_code=400,
            content={"error": "EMPTY_INPUT", "message": "질문을 입력해 주세요."},
        )
    if len(body.message) > MAX_MESSAGE_LENGTH:
        return JSONResponse(
            status_code=400,
            content={
                "error": "TOO_LONG",
                "message": f"질문은 {MAX_MESSAGE_LENGTH}자까지 입력할 수 있습니다. (지금 {len(body.message)}자)",
            },
        )

    recent_chats = get_chats(user_id, 5)
    # DB에서 최신순으로 받은 기록을 AI에는 대화 순서대로 전달한다.
    history = [(row["question"], row["answer"]) for row in reversed(recent_chats)]
    try:
        answer = await ask_ai(history, body.message)
    except AIError as exc:
        return JSONResponse(
            status_code=exc.status_code,
            content={"error": exc.error, "message": exc.message},
        )
    # 답을 받은 뒤에 저장한다 — AI가 실패하면 여기까지 오지 않아 실패한 질문은 남지 않는다
    # SQLite 저장은 몇 ms라 동기 함수로 둔다. 서버를 오래 붙잡는 건 AI 대기뿐이다
    save_chat(user_id, body.message, answer)
    return {"answer": answer}
