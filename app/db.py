import logging
import sqlite3
from contextlib import closing
from pathlib import Path

# 저장소 맨 위의 chatbot.db — *.db는 .gitignore가 커밋에서 뺀다
DB_PATH = Path(__file__).resolve().parent.parent / "chatbot.db"
log = logging.getLogger(__name__)


def connect():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row  # 결과를 r["question"]처럼 칸 이름으로 꺼낸다
    conn.execute("PRAGMA foreign_keys = ON")  # 없는 사용자·방 번호로는 저장이 안 되게 (SQLite는 연결마다 켜야 한다)
    conn.execute("PRAGMA journal_mode = WAL")  # 저장하는 동안에도 다른 요청이 읽을 수 있게
    conn.execute("PRAGMA busy_timeout = 5000")  # 두 요청이 동시에 저장하면 바로 'database is locked' 대신 5초까지 기다린다
    return conn


def init_db():
    # created_at 기본값은 UTC + Z 모양(2026-12-07T05:00:00Z) — 화면이 new Date()로 바로 읽는다
    with closing(connect()) as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS users (
                id            INTEGER PRIMARY KEY,
                username      TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                created_at    TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
            );
            CREATE TABLE IF NOT EXISTS chats (
                id         INTEGER PRIMARY KEY,
                user_id    INTEGER NOT NULL REFERENCES users(id),
                question   TEXT NOT NULL,
                answer     TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
            );
        """)


def save_chat(user_id, question, answer):
    # closing은 연결을 닫고, 안쪽 with conn은 끝나면 commit·에러면 rollback 한다
    try:
        with closing(connect()) as conn:
            with conn:
                cur = conn.execute(
                    "INSERT INTO chats (user_id, question, answer) VALUES (?, ?, ?)",
                    (user_id, question, answer),
                )
    except sqlite3.Error:
        # 질문 내용은 로그에 쓰지 않는다 — user_id로 DB에서 찾아볼 수 있고, 서버 로그에 개인 글이 쌓이지 않게
        log.exception("db_save_fail user_id=%s", user_id)  # exception은 원인(traceback)까지 같이 남긴다
        raise  # 응답 모양(500 DB_ERROR)은 main.py 처리기가 만든다
    log.info("db_save_success user_id=%s chat_id=%s", user_id, cur.lastrowid)


def get_chats(user_id, limit=None):
    # id 순으로 정렬한다 — created_at은 초 단위라 같은 초에 두 번 물으면 순서가 섞인다
    with closing(connect()) as conn:
        rows = conn.execute(
            "SELECT question, answer, created_at FROM chats"
            " WHERE user_id = ? ORDER BY id DESC LIMIT ?",
            (user_id, -1 if limit is None else limit),  # SQLite에서 LIMIT -1은 '제한 없음'
        ).fetchall()
    return [dict(r) for r in rows]
