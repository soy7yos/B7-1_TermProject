import unittest
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
import sqlite3
from unittest.mock import patch

from fastapi.testclient import TestClient

from app import db
from app.auth import get_current_user
from app.main import app


class MainAppTests(unittest.TestCase):
    def setUp(self):
        folder = self.enterContext(TemporaryDirectory())
        self.enterContext(patch.object(db, "DB_PATH", Path(folder) / "test.db"))
        self.client = self.enterContext(TestClient(app))

    def test_health_is_open_without_login(self):
        response = self.client.get("/health")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok"})

    def test_every_response_gets_security_headers(self):
        for path in ("/health", "/login"):
            with self.subTest(path=path):
                headers = self.client.get(path).headers
                self.assertEqual(headers["x-content-type-options"], "nosniff")
                self.assertEqual(headers["x-frame-options"], "DENY")
                self.assertEqual(headers["referrer-policy"], "same-origin")

    def test_only_json_responses_are_not_stored(self):
        # 오류 처리기가 만든 401 JSON도 미들웨어를 지나 no-store가 붙는다
        self.assertEqual(self.client.get("/api/me/chats").headers["cache-control"], "no-store")
        self.assertEqual(self.client.get("/health").headers["cache-control"], "no-store")
        self.assertNotIn("cache-control", self.client.get("/login").headers)  # 화면 HTML엔 개인 데이터가 없다

    def test_unknown_path_and_wrong_method_use_api_shape(self):
        response = self.client.get("/nope")
        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.json()["error"], "NOT_FOUND")

        response = self.client.delete("/chat")
        self.assertEqual(response.status_code, 405)
        self.assertEqual(response.json()["error"], "METHOD_NOT_ALLOWED")
        self.assertEqual(response.headers["allow"], "POST")

        # 로그인 필요는 여전히 401 AUTH_REQUIRED — 더 구체적인 처리기가 먼저 잡는다
        self.assertEqual(self.client.get("/api/me/chats").json()["error"], "AUTH_REQUIRED")

    def test_unknown_page_in_browser_gets_html_with_home_link(self):
        response = self.client.get("/nope", headers={"accept": "text/html"})
        self.assertEqual(response.status_code, 404)
        self.assertIn('href="/"', response.text)
        self.assertEqual(response.headers["x-frame-options"], "DENY")

    def login(self):
        # 형식 검사는 로그인 확인 뒤라 로그인한 사용자로 보낸다 (로그인 안 하면 형식이 틀려도 401)
        app.dependency_overrides[get_current_user] = lambda: 1
        self.addCleanup(app.dependency_overrides.clear)

    def test_malformed_request_gets_400_bad_request(self):
        self.login()
        cases = {
            "본문 없음": {"json": {}},
            "숫자 message": {"json": {"message": 123}},
            "JSON 아님": {"content": "not json", "headers": {"content-type": "application/json"}},
        }
        for name, kwargs in cases.items():
            with self.subTest(name), self.assertLogs("app.main", level="WARNING") as logs:
                response = self.client.post("/chat", **kwargs)
                self.assertEqual(response.status_code, 400)
                self.assertEqual(response.json()["error"], "BAD_REQUEST")
                self.assertIn("request_invalid method=POST path=/chat", logs.output[0])

        with self.assertLogs("app.main", level="WARNING"):
            response = self.client.get("/api/me/chats", params={"conversation_id": "abc"})
        self.assertEqual(response.json()["error"], "BAD_REQUEST")

    def test_invalid_request_log_leaves_out_the_question(self):
        self.login()
        with self.assertLogs("app.main", level="WARNING") as logs:
            self.client.post("/chat", json={"message": ["타이레놀 같이 먹어도 되나요"]})

        self.assertIn("fields=body.message", logs.output[0])
        self.assertNotIn("타이레놀", "".join(logs.output))

    def test_db_read_failure_is_logged(self):
        with (
            patch("app.main.connect", side_effect=sqlite3.OperationalError("disk I/O error")),
            self.assertLogs("app.main", level="ERROR") as logs,
        ):
            response = self.client.get("/health")

        self.assertEqual(response.status_code, 500)
        self.assertEqual(response.json()["error"], "DB_ERROR")
        self.assertIn("db_error method=GET path=/health", logs.output[0])
        self.assertIn("disk I/O error", logs.output[0])  # 원인(traceback)이 같이 남는다

    def test_one_chat_request_logs_share_one_request_id(self):
        db.init_db()  # 임시 DB에 표를 만들고, 저장이 되도록 사용자 1을 넣는다
        with closing(db.connect()) as conn, conn:
            conn.execute("INSERT INTO users (id, username, password_hash) VALUES (1, 'a', 'h')")
        self.login()
        with (
            patch("app.chat.ask_ai", return_value="답"),
            self.assertLogs(level="INFO") as logs,
        ):
            response = self.client.post("/chat", json={"message": "두통약 먹어도 되나요"})

        app_lines = [r for r in logs.records if r.name.startswith("app.")]
        events = [r.getMessage().split()[0] for r in app_lines]
        self.assertEqual(events, ["request_received", "db_save_success", "chat_done"])
        self.assertEqual(len({r.req for r in app_lines}), 1)  # 세 줄이 같은 번호
        self.assertEqual(app_lines[0].req, response.headers["x-request-id"])
        self.assertIn("status=ok", app_lines[-1].getMessage())

    def test_each_request_gets_its_own_id(self):
        first = self.client.get("/health").headers["x-request-id"]
        second = self.client.get("/health").headers["x-request-id"]
        self.assertNotEqual(first, second)


if __name__ == "__main__":
    unittest.main()
