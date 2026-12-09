import sqlite3
import unittest
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from app import db

# 대화방이 생기기 전(PR #7) 표 모양 — 서버 DB가 지금 이 모양이다
OLD_SCHEMA = """
CREATE TABLE users (
    id INTEGER PRIMARY KEY, username TEXT NOT NULL UNIQUE, password_hash TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
);
CREATE TABLE chats (
    id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id),
    question TEXT NOT NULL, answer TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
);
INSERT INTO users (id, username, password_hash) VALUES (1, 'a', 'h'), (2, 'b', 'h');
INSERT INTO chats (user_id, question, answer, created_at) VALUES
    (1, 'q1', 'a1', '2026-12-08T01:00:00Z'),
    (1, 'q2', 'a2', '2026-12-08T02:00:00Z'),
    (2, 'q3', 'a3', '2026-12-08T03:00:00Z');
"""


class MigrateTests(unittest.TestCase):
    def setUp(self):
        folder = self.enterContext(TemporaryDirectory())
        self.path = Path(folder) / "test.db"
        self.enterContext(patch.object(db, "DB_PATH", self.path))

    def _query(self, sql):
        with closing(db.connect()) as conn:
            return [tuple(r) for r in conn.execute(sql)]

    def test_old_chats_move_to_one_room_per_user(self):
        with closing(sqlite3.connect(self.path)) as conn:
            conn.executescript(OLD_SCHEMA)

        db.init_db()

        self.assertEqual(self._query("PRAGMA user_version"), [(1,)])
        self.assertEqual(
            self._query("SELECT user_id, title, created_at, updated_at FROM conversations ORDER BY user_id"),
            [
                (1, "이전 대화", "2026-12-08T01:00:00Z", "2026-12-08T02:00:00Z"),
                (2, "이전 대화", "2026-12-08T03:00:00Z", "2026-12-08T03:00:00Z"),
            ],
        )
        # 각 대화가 자기 사용자의 방에 들어갔는지
        self.assertEqual(
            self._query(
                "SELECT COUNT(*) FROM chats JOIN conversations c ON c.id = chats.conversation_id"
                " WHERE c.user_id = chats.user_id"
            ),
            [(3,)],
        )
        self.assertEqual(self._query("PRAGMA foreign_key_check"), [])

    def test_running_twice_does_not_duplicate_rooms(self):
        with closing(sqlite3.connect(self.path)) as conn:
            conn.executescript(OLD_SCHEMA)

        db.init_db()
        db.init_db()  # 서버가 다시 뜬 경우

        self.assertEqual(self._query("SELECT COUNT(*) FROM conversations"), [(2,)])

    def test_new_db_gets_same_tables(self):
        db.init_db()

        self.assertEqual(self._query("PRAGMA user_version"), [(1,)])
        tables = {r[0] for r in self._query("SELECT name FROM sqlite_master WHERE type = 'table'")}
        self.assertEqual(tables, {"users", "chats", "conversations", "chat_requests"})


if __name__ == "__main__":
    unittest.main()
