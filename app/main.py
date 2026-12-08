from dotenv import load_dotenv

load_dotenv()  # 아래 모듈들이 import될 때 키를 읽을 수 있게 .env를 가장 먼저 불러온다

from fastapi import FastAPI

from app import auth, chat, history, pages
from app.db import init_db

init_db()  # 서버가 뜰 때 표가 없으면 만든다 (IF NOT EXISTS라 다시 떠도 기존 기록은 그대로)

app = FastAPI(title="B7-1 AI 챗봇")

# 기능마다 라우터 파일을 따로 두고 여기선 등록만 한다 — 넷이 같은 파일을 고치다 충돌하지 않게
app.include_router(pages.router)
app.include_router(auth.router)
app.include_router(chat.router)
app.include_router(history.router)
