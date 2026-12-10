import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from fastapi.testclient import TestClient

from app import db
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


if __name__ == "__main__":
    unittest.main()
