import logging
import sqlite3
import time
from collections import defaultdict, deque

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from app.ai import AIError, ask_ai
from app.auth import get_current_user
from app.db import get_chats, is_my_conversation, save_chat, save_chat_request

router = APIRouter()
log = logging.getLogger(__name__)

MAX_MESSAGE_LENGTH = 1000  # 질문 최대 글자 수 — 넘으면 AI를 부르지 않고 400
RATE_LIMIT = 10  # 한 사용자가 RATE_WINDOW초 안에 보낼 수 있는 질문 수 — 넘으면 AI를 부르지 않고 429
RATE_WINDOW = 60

# 사용자별로 최근 1분 안에 받은 요청 시각. 요청이 들어오는 순간 세서, 답을 기다리는 동안 여러 개를 동시에 보내도 막힌다
# shortcut: 서버 메모리라 재시작하면 비고 uvicorn 프로세스 하나에서만 맞다, 프로세스를 늘리면 DB나 Redis로 옮긴다
recent_requests = defaultdict(deque)


class ChatRequest(BaseModel):
    message: str
    conversation_id: int | None = None  # 없으면 새 대화방


def error(status_code, code, message):
    return JSONResponse(status_code=status_code, content={"error": code, "message": message})


# Depends로 받으면 로그인 확인이 get_current_user 한 곳에 모여, 교체할 때 이 파일은 그대로다
@router.post("/chat")
async def chat(body: ChatRequest, user_id: int = Depends(get_current_user)):
    # 요청마다 운영 기록(chat_requests)을 한 줄 남긴다 — 성공·실패 모두. latency_ms = 요청을 받고 응답을 만들 때까지
    started = time.perf_counter()
    try:
        status, conversation_id, response = await answer(body, user_id)
    except sqlite3.Error:
        # DB 오류 응답(500 DB_ERROR)은 main.py 처리기가 만든다. 여기선 기록만 남기고 그대로 넘긴다
        done(user_id, None, "DB_ERROR", started)
        raise
    done(user_id, conversation_id, status, started)
    return response


def done(user_id, conversation_id, status, started):
    latency = elapsed_ms(started)
    save_chat_request(user_id, conversation_id, status, latency)
    # 요청 하나의 결과를 한 줄로 — 같은 req 번호의 줄들 중 누가 보냈고 어떻게 끝났는지는 이 줄이 알려 준다
    log.info("chat_done user_id=%s conversation_id=%s status=%s latency_ms=%s", user_id, conversation_id, status, latency)


def elapsed_ms(started):
    return round((time.perf_counter() - started) * 1000)


def over_rate_limit(user_id):
    now = time.monotonic()  # 시계를 바꿔도 거꾸로 가지 않는 시간 — 간격 재기용
    times = recent_requests[user_id]
    while times and now - times[0] >= RATE_WINDOW:  # 1분이 지난 요청은 버린다
        times.popleft()
    if len(times) >= RATE_LIMIT:
        return True  # 막힌 요청은 세지 않는다 — 1분 동안 멈추면 다시 보낼 수 있다
    times.append(now)
    return False


async def answer(body, user_id):
    # 돌려주는 값: (운영 기록 status, 확인된 방 번호, 응답)
    # 속도 제한을 가장 먼저 — 너무 자주 보내면 방 확인·AI 호출·저장을 하나도 하지 않는다
    if over_rate_limit(user_id):
        return "TOO_MANY_REQUESTS", None, error(
            429, "TOO_MANY_REQUESTS", f"질문을 너무 자주 보냈어요. 1분에 {RATE_LIMIT}번까지 보낼 수 있어요. 잠시 뒤 다시 보내 주세요."
        )
    # 방 확인을 맨 먼저 — 확인 전의 방 번호는 운영 기록에도 남기지 않는다(없는 번호면 외래 키에 걸린다)
    room = body.conversation_id
    if room is not None and not is_my_conversation(user_id, room):
        # 없는 방과 남의 방을 똑같이 404 — 남의 방이 있다는 사실도 알려 주지 않게
        return "NOT_FOUND", None, error(404, "NOT_FOUND", "대화방을 찾을 수 없어요.")

    # 입력 검증: AI를 부르기 전에 막는다 — 잘못된 질문은 AI 호출도, DB 저장도 하지 않는다
    if not body.message.strip():  # 빈 문자열·공백·줄바꿈만 있는 경우
        return "EMPTY_INPUT", room, error(400, "EMPTY_INPUT", "질문을 입력해 주세요.")
    if len(body.message) > MAX_MESSAGE_LENGTH:
        return "TOO_LONG", room, error(
            400,
            "TOO_LONG",
            f"질문은 {MAX_MESSAGE_LENGTH}자까지 입력할 수 있습니다. (지금 {len(body.message)}자)",
        )

    # 문맥은 같은 방의 최근 5개만 — 새 방이면 빈 문맥이라 앞 방 내용을 끌고 오지 않는다
    recent_chats = get_chats(user_id, 5, room) if room is not None else []
    # DB에서 최신순으로 받은 기록을 AI에는 대화 순서대로 전달한다.
    history = [(row["question"], row["answer"]) for row in reversed(recent_chats)]
    try:
        reply = await ask_ai(history, body.message)
    except AIError as exc:
        return exc.error, room, error(exc.status_code, exc.error, exc.message)
    # 답을 받은 뒤에 저장한다 — AI가 실패하면 여기까지 오지 않아 실패한 질문도, 빈 방도 남지 않는다
    # SQLite 저장은 몇 ms라 동기 함수로 둔다. 서버를 오래 붙잡는 건 AI 대기뿐이다
    room = save_chat(user_id, body.message, reply, room)
    return "ok", room, {"answer": reply, "conversation_id": room}
