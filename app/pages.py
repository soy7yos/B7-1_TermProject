from pathlib import Path

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

BASE_DIR = Path(__file__).resolve().parent.parent  # 저장소 맨 위 — 어디서 실행해도 같은 폴더를 찾는다
templates = Jinja2Templates(directory=BASE_DIR / "templates")

router = APIRouter()

# static/(chat.js)을 /static 주소로 내준다 — main.py를 고치지 않으려고 이 라우터에 붙인다
router.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")


@router.get("/", response_class=HTMLResponse)
async def chat_page(request: Request):
    # 로그인 확인은 로그인 담당(이슈 #4)이 붙인다
    return templates.TemplateResponse(request, "chat.html")
