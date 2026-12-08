from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from app.ai import AIError, ask_ai
from app.auth import get_current_user
from app.db import save_chat

router = APIRouter()


class ChatRequest(BaseModel):
    message: str


# Depends로 받으면 로그인 확인이 get_current_user 한 곳에 모여, 교체할 때 이 파일은 그대로다
@router.post("/chat")
async def chat(body: ChatRequest, user_id: int = Depends(get_current_user)):
    try:
        answer = await ask_ai([], body.message)
    except AIError as exc:
        return JSONResponse(
            status_code=exc.status_code,
            content={"error": exc.error, "message": exc.message},
        )
    # 답을 받은 뒤에 저장한다 — AI가 실패하면 여기까지 오지 않아 실패한 질문은 남지 않는다
    # SQLite 저장은 몇 ms라 동기 함수로 둔다. 서버를 오래 붙잡는 건 AI 대기뿐이다
    save_chat(user_id, body.message, answer)
    return {"answer": answer}
