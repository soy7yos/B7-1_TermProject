import unittest
from collections import deque
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app import chat, db
from app.auth import get_current_user


class RateLimitTests(unittest.TestCase):
    def setUp(self):
        folder = self.enterContext(TemporaryDirectory())
        self.enterContext(patch.object(db, "DB_PATH", Path(folder) / "test.db"))
        db.init_db()
        with closing(db.connect()) as conn, conn:
            conn.execute("INSERT INTO users (id, username, password_hash) VALUES (1, 'a', 'h'), (2, 'b', 'h')")

        chat.recent_requests.clear()
        self.user = 1
        app = FastAPI()
        app.dependency_overrides[get_current_user] = lambda: self.user
        app.include_router(chat.router)
        self.client = self.enterContext(TestClient(app))
        self.ask_ai = self.enterContext(patch.object(chat, "ask_ai", return_value="답"))

    def _ask(self):
        return self.client.post("/chat", json={"message": "비타민 D"})

    def test_eleventh_request_in_a_minute_is_429_without_calling_ai(self):
        for _ in range(chat.RATE_LIMIT):
            self.assertEqual(self._ask().status_code, 200)

        response = self._ask()

        self.assertEqual(response.status_code, 429)
        self.assertEqual(response.json()["error"], "TOO_MANY_REQUESTS")
        self.assertEqual(self.ask_ai.call_count, chat.RATE_LIMIT)  # 막힌 요청은 AI를 부르지 않는다
        with closing(db.connect()) as conn:
            last = tuple(conn.execute(
                "SELECT user_id, conversation_id, status FROM chat_requests ORDER BY id DESC LIMIT 1"
            ).fetchone())
        self.assertEqual(last, (1, None, "TOO_MANY_REQUESTS"))  # 운영 기록엔 남는다

    def test_other_user_is_not_blocked(self):
        for _ in range(chat.RATE_LIMIT + 1):
            self._ask()

        self.user = 2
        self.assertEqual(self._ask().status_code, 200)

    def test_requests_older_than_a_minute_do_not_count(self):
        for _ in range(chat.RATE_LIMIT):
            self._ask()
        # 1분을 기다리는 대신 기록된 시각을 61초 앞으로 옮긴다
        chat.recent_requests[1] = deque(t - 61 for t in chat.recent_requests[1])

        self.assertEqual(self._ask().status_code, 200)


if __name__ == "__main__":
    unittest.main()
