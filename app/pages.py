from pathlib import Path

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.auth import AuthenticationRequired, get_current_user

BASE_DIR = Path(__file__).resolve().parent.parent  # 저장소 맨 위 — 어디서 실행해도 같은 폴더를 찾는다
templates = Jinja2Templates(directory=BASE_DIR / "templates")

router = APIRouter()

# static/(chat.js)을 /static 주소로 내준다 — main.py를 고치지 않으려고 이 라우터에 붙인다
router.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")


@router.get("/", response_class=HTMLResponse)
async def chat_page(request: Request):
    # 로그인 안 했으면 채팅 화면 대신 로그인 화면으로 보낸다 — API처럼 401 JSON을 주면 브라우저에 글자만 뜬다
    try:
        get_current_user(request)
    except AuthenticationRequired:
        return RedirectResponse("/login", status_code=303)
    return templates.TemplateResponse(request, "chat.html")
