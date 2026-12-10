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
        # user_version은 DB 파일에 적힌 번호 — 옮기기를 한 번만 하려고 쓴다(서버가 다시 떠도 "이전 대화" 방이 겹쳐 생기지 않게)
        if conn.execute("PRAGMA user_version").fetchone()[0] < 1:
            conn.executescript(MIGRATE_V1)


# 대화방·운영 기록 추가. BEGIN~COMMIT으로 묶어 중간에 실패하면 전부 되돌린다(연결을 닫을 때 rollback)
MIGRATE_V1 = """
BEGIN;
ALTER TABLE users ADD COLUMN last_login_at TEXT;
CREATE TABLE conversations (
    id         INTEGER PRIMARY KEY,
    user_id    INTEGER NOT NULL REFERENCES users(id),
    title      TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
);
ALTER TABLE chats ADD COLUMN conversation_id INTEGER REFERENCES conversations(id);
-- /chat 요청 하나마다 한 줄(성공·실패 모두). 질문 내용은 chats에만 두고 여기엔 남기지 않는다
CREATE TABLE chat_requests (
    id              INTEGER PRIMARY KEY,
    user_id         INTEGER NOT NULL REFERENCES users(id),
    conversation_id INTEGER REFERENCES conversations(id),
    status          TEXT NOT NULL,
    latency_ms      INTEGER,
    created_at      TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
);
-- 이미 있는 대화는 사용자마다 "이전 대화" 방 하나로 모은다. users에 없는 사용자의 대화는 방 없이 남는다(foreign_key_check로 보인다)
INSERT INTO conversations (user_id, title, created_at, updated_at)
    SELECT user_id, '이전 대화', MIN(created_at), MAX(created_at) FROM chats
    WHERE user_id IN (SELECT id FROM users) GROUP BY user_id;
UPDATE chats SET conversation_id = (SELECT id FROM conversations WHERE user_id = chats.user_id);
-- 방 열기·내 대화·사이드바·통계가 표 전체를 훑지 않게
CREATE INDEX idx_chats_conversation ON chats(conversation_id, id);
CREATE INDEX idx_chats_user ON chats(user_id, id);
CREATE INDEX idx_conversations_user ON conversations(user_id, updated_at);
CREATE INDEX idx_chat_requests_created ON chat_requests(created_at);
PRAGMA user_version = 1;
COMMIT;
"""


TITLE_LENGTH = 30  # 방 제목 = 첫 질문 앞 30자
SEARCH_LIMIT = 50  # 검색 결과 최대 개수 — 응답이 너무 커지지 않게


def save_chat(user_id, question, answer, conversation_id=None):
    # conversation_id가 없으면 방을 새로 만든다. 방과 대화를 한 번에 저장해서, 저장이 실패하면 빈 방도 남지 않는다
    # closing은 연결을 닫고, 안쪽 with conn은 끝나면 commit·에러면 rollback 한다
    try:
        with closing(connect()) as conn:
            with conn:
                if conversation_id is None:
                    conversation_id = conn.execute(
                        "INSERT INTO conversations (user_id, title) VALUES (?, ?)",
                        (user_id, question.strip()[:TITLE_LENGTH]),
                    ).lastrowid
                else:
                    conn.execute(
                        "UPDATE conversations SET updated_at = strftime('%Y-%m-%dT%H:%M:%SZ', 'now') WHERE id = ?",
                        (conversation_id,),
                    )
                cur = conn.execute(
                    "INSERT INTO chats (user_id, conversation_id, question, answer) VALUES (?, ?, ?, ?)",
                    (user_id, conversation_id, question, answer),
                )
    except sqlite3.Error:
        # 질문 내용은 로그에 쓰지 않는다 — user_id로 DB에서 찾아볼 수 있고, 서버 로그에 개인 글이 쌓이지 않게
        log.exception("db_save_fail user_id=%s", user_id)  # exception은 원인(traceback)까지 같이 남긴다
        raise  # 응답 모양(500 DB_ERROR)은 main.py 처리기가 만든다
    log.info("db_save_success user_id=%s conversation_id=%s chat_id=%s", user_id, conversation_id, cur.lastrowid)
    return conversation_id


def save_chat_request(user_id, conversation_id, status, latency_ms):
    # 운영 기록 한 줄. 여기서 실패해도 사용자 응답은 그대로 나가게 예외를 삼키고 로그만 남긴다
    try:
        with closing(connect()) as conn:
            with conn:
                conn.execute(
                    "INSERT INTO chat_requests (user_id, conversation_id, status, latency_ms) VALUES (?, ?, ?, ?)",
                    (user_id, conversation_id, status, latency_ms),
                )
    except sqlite3.Error:
        log.exception("chat_request_save_fail user_id=%s status=%s", user_id, status)


def get_chats(user_id, limit=None, conversation_id=None):
    # conversation_id가 없으면 내 전체 기록, 있으면 그 방만
    # id 순으로 정렬한다 — created_at은 초 단위라 같은 초에 두 번 물으면 순서가 섞인다
    with closing(connect()) as conn:
        rows = conn.execute(
            "SELECT conversation_id, question, answer, created_at FROM chats"
            " WHERE user_id = ? AND (? IS NULL OR conversation_id = ?) ORDER BY id DESC LIMIT ?",
            (user_id, conversation_id, conversation_id, -1 if limit is None else limit),  # SQLite에서 LIMIT -1은 '제한 없음'
        ).fetchall()
    return [dict(r) for r in rows]


def get_conversations(user_id):
    # 마지막 질문이 최근인 방부터. updated_at은 초 단위라, 같은 초면 마지막 대화 번호로 가른다
    with closing(connect()) as conn:
        rows = conn.execute(
            "SELECT id, title, updated_at FROM conversations c WHERE user_id = ?"
            " ORDER BY updated_at DESC, (SELECT MAX(id) FROM chats WHERE conversation_id = c.id) DESC",
            (user_id,),
        ).fetchall()
    return [dict(r) for r in rows]


def is_my_conversation(user_id, conversation_id):
    # 없는 방과 남의 방을 똑같이 False로 — 남의 방이 있다는 사실도 알려 주지 않게(API는 둘 다 404)
    with closing(connect()) as conn:
        row = conn.execute(
            "SELECT 1 FROM conversations WHERE id = ? AND user_id = ?", (conversation_id, user_id)
        ).fetchone()
    return row is not None


def search_chats(user_id, q):
    # LIKE에서 %는 '아무 글자', _는 '한 글자'라는 뜻이다. 앞에 \를 붙여 글자 그대로 찾게 한다
    # 안 그러면 '%'만 검색해도 모든 기록이 걸린다. \ 자신도 먼저 바꿔야 사용자가 친 \가 표시로 읽히지 않는다
    word = q.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    pattern = f"%{word}%"
    with closing(connect()) as conn:
        rows = conn.execute(
            "SELECT conversation_id, question, answer, created_at FROM chats WHERE user_id = ?"
            " AND (question LIKE ? ESCAPE '\\' OR answer LIKE ? ESCAPE '\\') ORDER BY id DESC LIMIT ?",
            (user_id, pattern, pattern, SEARCH_LIMIT),
        ).fetchall()
    return [dict(r) for r in rows]
