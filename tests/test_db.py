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


class RoomTests(unittest.TestCase):
    def setUp(self):
        folder = self.enterContext(TemporaryDirectory())
        self.enterContext(patch.object(db, "DB_PATH", Path(folder) / "test.db"))
        db.init_db()
        with closing(db.connect()) as conn, conn:
            conn.execute("INSERT INTO users (id, username, password_hash) VALUES (1, 'a', 'h'), (2, 'b', 'h')")

    def test_save_without_room_makes_new_room_titled_by_question(self):
        room = db.save_chat(1, "  " + "가" * 40, "답")

        self.assertEqual(db.get_conversations(1)[0]["title"], "가" * 30)
        self.assertEqual(db.get_chats(1, conversation_id=room)[0]["conversation_id"], room)

    def test_save_with_room_stays_in_that_room_and_moves_it_to_top(self):
        first = db.save_chat(1, "q1", "a1")
        second = db.save_chat(1, "q2", "a2")

        self.assertEqual(db.save_chat(1, "q3", "a3", first), first)

        self.assertEqual([r["question"] for r in db.get_chats(1, conversation_id=first)], ["q3", "q1"])
        self.assertEqual([r["id"] for r in db.get_conversations(1)], [first, second])

    def test_other_users_room_is_not_mine(self):
        room = db.save_chat(1, "q", "a")

        self.assertTrue(db.is_my_conversation(1, room))
        self.assertFalse(db.is_my_conversation(2, room))
        self.assertFalse(db.is_my_conversation(1, 999))
        self.assertEqual(db.get_conversations(2), [])

    def test_search_treats_percent_and_underscore_as_plain_letters(self):
        db.save_chat(1, "흡수율 100%인가요?", "a")
        db.save_chat(1, "비타민", "a")
        db.save_chat(2, "남의 100%", "a")

        self.assertEqual([r["question"] for r in db.search_chats(1, "%")], ["흡수율 100%인가요?"])
        self.assertEqual(db.search_chats(1, "_"), [])
        self.assertEqual([r["question"] for r in db.search_chats(1, "비타")], ["비타민"])

    def test_search_returns_at_most_limit(self):
        room = db.save_chat(1, "q", "a")
        for i in range(db.SEARCH_LIMIT):
            db.save_chat(1, f"q{i}", "a", room)

        self.assertEqual(len(db.search_chats(1, "q")), db.SEARCH_LIMIT)


if __name__ == "__main__":
    unittest.main()
