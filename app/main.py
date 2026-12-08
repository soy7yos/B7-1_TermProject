import logging
import sqlite3

from dotenv import load_dotenv

load_dotenv()  # 아래 모듈들이 import될 때 키를 읽을 수 있게 .env를 가장 먼저 불러온다

# 모든 모듈이 같은 모양(시간 수준 모듈 이벤트 key=value)으로 찍게 여기서 한 번만 정한다
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app import auth, chat, history, pages
from app.db import init_db

init_db()  # 서버가 뜰 때 표가 없으면 만든다 (IF NOT EXISTS라 다시 떠도 기존 기록은 그대로)

app = FastAPI(title="B7-1 AI 챗봇")
log = logging.getLogger(__name__)


# 미들웨어는 모든 요청이 라우터보다 먼저 지나는 자리라, 기능 파일을 안 고치고 한 곳에서 요청 수신을 남긴다
@app.middleware("http")
async def log_request(request: Request, call_next):
    log.info("request_received method=%s path=%s", request.method, request.url.path)
    return await call_next(request)


# FastAPI는 JSON에 charset을 안 붙여 Safari 주소창이 한글을 깨뜨린다 — 모든 JSON 응답을 여기서 한 번에 utf-8로 밝힌다
@app.middleware("http")
async def json_utf8(request: Request, call_next):
    response = await call_next(request)
    if response.headers.get("content-type") == "application/json":
        response.headers["content-type"] = "application/json; charset=utf-8"
    return response


# DB 오류를 여기서 한 번에 API 약속 모양으로 바꾼다 — chat.py·history.py가 각자 try를 두지 않아도 된다
@app.exception_handler(sqlite3.Error)
async def db_error(request: Request, exc: sqlite3.Error):
    return JSONResponse(
        status_code=500,
        content={"error": "DB_ERROR", "message": "대화 기록을 처리하지 못했어요. 잠시 후 다시 시도해 주세요."},
    )


@app.exception_handler(auth.AuthenticationRequired)
async def authentication_required(request: Request, exc: auth.AuthenticationRequired):
    return JSONResponse(
        status_code=401,
        content={"error": "AUTH_REQUIRED", "message": exc.detail},
    )


# 기능마다 라우터 파일을 따로 두고 여기선 등록만 한다 — 넷이 같은 파일을 고치다 충돌하지 않게
app.include_router(pages.router)
app.include_router(auth.router)
app.include_router(chat.router)
app.include_router(history.router)
