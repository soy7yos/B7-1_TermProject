import contextvars
import logging
import sqlite3
import uuid
from contextlib import closing

from dotenv import load_dotenv

load_dotenv()  # 아래 모듈들이 import될 때 키를 읽을 수 있게 .env를 가장 먼저 불러온다

# 요청마다 짧은 번호를 하나 정해 두면, 두 사람이 동시에 물어도 로그 줄을 요청별로 묶어 볼 수 있다
# contextvars는 요청(작업)마다 따로 보관되는 값이라, 동시에 들어온 요청끼리 번호가 섞이지 않는다
request_id = contextvars.ContextVar("request_id", default="-")
_make_record = logging.getLogRecordFactory()


# 로그 한 줄이 만들어질 때마다 지금 요청의 번호를 붙인다 — 각 파일의 로그 문장은 하나도 안 고쳐도 된다
def _record_with_request_id(*args, **kwargs):
    record = _make_record(*args, **kwargs)
    record.req = request_id.get()
    return record


logging.setLogRecordFactory(_record_with_request_id)

# 모든 모듈이 같은 모양(시간 수준 모듈 요청번호 이벤트 key=value)으로 찍게 여기서 한 번만 정한다
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s req=%(req)s %(message)s")

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import HTMLResponse, JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app import auth, chat, history, pages
from app.db import connect, init_db

init_db()  # 서버가 뜰 때 표가 없으면 만든다 (IF NOT EXISTS라 다시 떠도 기존 기록은 그대로)

app = FastAPI(title="B7-1 AI 챗봇")
log = logging.getLogger(__name__)


# 미들웨어는 모든 요청이 라우터보다 먼저 지나는 자리라, 기능 파일을 안 고치고 한 곳에서 요청 수신을 남긴다
@app.middleware("http")
async def log_request(request: Request, call_next):
    req = uuid.uuid4().hex[:8]
    request_id.set(req)  # 여기서 정하면 이 요청이 거치는 라우터·AI 호출·DB 저장 로그에 같은 번호가 붙는다
    log.info("request_received method=%s path=%s", request.method, request.url.path)
    response = await call_next(request)
    response.headers["X-Request-ID"] = req  # 사용자가 오류를 알려 올 때 이 번호로 서버 로그를 바로 찾는다
    return response


# FastAPI는 JSON에 charset을 안 붙여 Safari 주소창이 한글을 깨뜨린다 — 모든 JSON 응답을 여기서 한 번에 utf-8로 밝힌다
@app.middleware("http")
async def json_utf8(request: Request, call_next):
    response = await call_next(request)
    if response.headers.get("content-type") == "application/json":
        response.headers["content-type"] = "application/json; charset=utf-8"
    return response


# 모든 응답에 브라우저 보안 헤더를 한 번에 붙인다 — 페이지·API 파일을 하나도 안 고쳐도 된다
@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"  # 파일 종류를 추측해 스크립트로 실행하지 않게
    response.headers["X-Frame-Options"] = "DENY"  # 다른 사이트가 우리 화면을 몰래 틀 안에 넣어 클릭을 속이지 못하게
    response.headers["Referrer-Policy"] = "same-origin"  # 다른 사이트로 넘어갈 때 우리 주소를 알려 주지 않게
    # JSON 응답에는 내 대화·방 목록이 담긴다 — 브라우저나 중간 서버가 저장해 두지 않게 한다
    if response.headers.get("content-type", "").startswith("application/json"):
        response.headers["Cache-Control"] = "no-store"
    return response


# 서버가 살아 있는지 보는 주소 — 로그인 없이 열리고, DB 파일도 실제로 열어 본다(열리지 않으면 아래 처리기가 500 DB_ERROR)
@app.get("/health")
def health():
    with closing(connect()) as conn:
        conn.execute("SELECT 1")
    return {"status": "ok"}


# DB 오류를 여기서 한 번에 API 약속 모양으로 바꾼다 — chat.py·history.py가 각자 try를 두지 않아도 된다
@app.exception_handler(sqlite3.Error)
async def db_error(request: Request, exc: sqlite3.Error):
    # 저장 실패는 db.py가 남기지만 조회(대화 목록·검색·/health) 실패는 여기 말곤 흔적이 없다 — 원인(traceback)까지 남긴다
    log.error("db_error method=%s path=%s", request.method, request.url.path, exc_info=exc)
    return JSONResponse(
        status_code=500,
        content={"error": "DB_ERROR", "message": "대화 기록을 처리하지 못했어요. 잠시 후 다시 시도해 주세요."},
    )


# 본문이 없거나 message가 글자가 아니거나 JSON이 아닌 요청도 FastAPI 기본 422 {"detail"} 대신 약속 모양으로 — 화면은 message 하나만 읽으면 된다
@app.exception_handler(RequestValidationError)
async def bad_request(request: Request, exc: RequestValidationError):
    # 어느 칸이 틀렸는지만 남긴다 — exc.errors()의 input에는 사용자가 보낸 질문이 그대로 들어 있다
    fields = ",".join(".".join(map(str, e["loc"])) for e in exc.errors())
    log.warning("request_invalid method=%s path=%s fields=%s", request.method, request.url.path, fields)
    return JSONResponse(
        status_code=400,
        content={"error": "BAD_REQUEST", "message": "요청 형식이 올바르지 않아요. 화면을 새로고침한 뒤 다시 시도해 주세요."},
    )


# 없는 주소(404)·허용 안 된 방식(405)도 기본 {"detail"} 대신 약속 모양으로 — 로그인 필요(401)는 아래 더 구체적인 처리기가 먼저 잡는다
HTTP_ERRORS = {
    404: ("NOT_FOUND", "요청한 주소를 찾을 수 없어요."),
    405: ("METHOD_NOT_ALLOWED", "이 주소에서 허용되지 않는 요청 방식이에요."),
}
NOT_FOUND_PAGE = (
    '<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width">'
    '<title>페이지를 찾을 수 없어요</title><p>페이지를 찾을 수 없어요. <a href="/">처음 화면으로</a></p></html>'
)


@app.exception_handler(StarletteHTTPException)
async def http_error(request: Request, exc: StarletteHTTPException):
    code, message = HTTP_ERRORS.get(exc.status_code, ("HTTP_ERROR", str(exc.detail)))
    log.info("http_error status=%s method=%s path=%s", exc.status_code, request.method, request.url.path)
    # 브라우저 주소창으로 없는 페이지를 열면 JSON 글자 대신 처음 화면으로 돌아갈 링크를 보여 준다
    if exc.status_code == 404 and "text/html" in request.headers.get("accept", ""):
        return HTMLResponse(NOT_FOUND_PAGE, status_code=404)
    return JSONResponse(status_code=exc.status_code, content={"error": code, "message": message}, headers=exc.headers)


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
