import unittest
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app import chat, db, history
from app.auth import get_current_user


class ConversationApiTests(unittest.TestCase):
    def setUp(self):
        folder = self.enterContext(TemporaryDirectory())
        self.enterContext(patch.object(db, "DB_PATH", Path(folder) / "test.db"))
        db.init_db()
        with closing(db.connect()) as conn, conn:
            conn.execute("INSERT INTO users (id, username, password_hash) VALUES (1, 'a', 'h'), (2, 'b', 'h')")

        chat.recent_requests.clear()  # 속도 제한 기록은 모듈에 남으므로, 앞 테스트에서 보낸 질문이 세지지 않게 비운다
        self.user = 1  # 테스트 중에 바꿔서 다른 사용자로 요청한다
        app = FastAPI()
        app.dependency_overrides[get_current_user] = lambda: self.user
        app.include_router(chat.router)
        app.include_router(history.router)
        self.client = self.enterContext(TestClient(app))
        self.ask_ai = self.enterContext(patch.object(chat, "ask_ai", return_value="답"))

    def _ask(self, message, conversation_id=None):
        body = {"message": message}
        if conversation_id is not None:
            body["conversation_id"] = conversation_id
        return self.client.post("/chat", json=body)

    def _requests(self):
        with closing(db.connect()) as conn:
            return [tuple(r) for r in conn.execute(
                "SELECT user_id, conversation_id, status, latency_ms IS NOT NULL FROM chat_requests ORDER BY id"
            )]

    def test_no_room_makes_new_room_and_room_keeps_its_own_context(self):
        first = self._ask("비타민 D").json()["conversation_id"]
        self.assertEqual(self._ask("하루 얼마나?", first).json(), {"answer": "답", "conversation_id": first})
        # 같은 방이면 앞 대화가 문맥으로 간다
        self.assertEqual(self.ask_ai.call_args.args[0], [("비타민 D", "답")])

        second = self._ask("오메가3").json()["conversation_id"]
        self.assertNotEqual(second, first)
        # 새 방은 앞 방 내용을 모른다
        self.assertEqual(self.ask_ai.call_args.args[0], [])

        rooms = self.client.get("/api/me/conversations").json()
        self.assertEqual([(r["id"], r["title"]) for r in rooms], [(second, "오메가3"), (first, "비타민 D")])
        self.assertEqual(
            [r["question"] for r in self.client.get(f"/api/me/chats?conversation_id={first}").json()],
            ["하루 얼마나?", "비타민 D"],
        )
        self.assertEqual(self._requests(), [(1, first, "ok", 1), (1, first, "ok", 1), (1, second, "ok", 1)])

    def test_other_users_room_is_404_and_nothing_is_saved(self):
        self.user = 2
        others = self._ask("남의 질문").json()["conversation_id"]
        self.user = 1
        self.ask_ai.reset_mock()

        for room in (others, 999):  # 남의 방과 없는 방은 같은 답
            with self.subTest(room=room):
                response = self._ask("끼어들기", room)
                self.assertEqual(response.status_code, 404)
                self.assertEqual(response.json()["error"], "NOT_FOUND")
                self.assertEqual(self.client.get(f"/api/me/chats?conversation_id={room}").status_code, 404)

        self.ask_ai.assert_not_called()
        self.assertEqual(self.client.get("/api/me/chats").json(), [])
        self.assertEqual(self.client.get("/api/me/conversations").json(), [])
        # 운영 기록엔 남지만 확인 안 된 방 번호는 남기지 않는다
        self.assertEqual(self._requests()[1:], [(1, None, "NOT_FOUND", 1), (1, None, "NOT_FOUND", 1)])

    def test_search_escapes_percent_and_underscore_and_shows_only_mine(self):
        self._ask("흡수율 100%인가요?")
        self._ask("비타민")
        self.user = 2
        self._ask("남의 100%")
        self.user = 1

        def search(q):
            return [r["question"] for r in self.client.get("/api/me/chats", params={"q": q}).json()]

        self.assertEqual(search("%"), ["흡수율 100%인가요?"])
        self.assertEqual(search("_"), [])
        self.assertEqual(search("비타"), ["비타민"])

    def test_room_and_search_together_is_400(self):
        response = self.client.get("/api/me/chats", params={"q": "a", "conversation_id": 1})

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["error"], "BAD_QUERY")


if __name__ == "__main__":
    unittest.main()
