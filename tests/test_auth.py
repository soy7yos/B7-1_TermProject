import os
import unittest
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

from app import auth, db


class SignupSessionTests(unittest.TestCase):
    def setUp(self):
        folder = self.enterContext(TemporaryDirectory())
        self.enterContext(patch.object(db, "DB_PATH", Path(folder) / "test.db"))
        self.enterContext(
            patch.dict(os.environ, {"SESSION_SECRET_KEY": "test-session-secret"})
        )
        db.init_db()

        app = FastAPI()
        app.include_router(auth.router)

        @app.get("/test/session-user")
        def session_user(user_id: int = Depends(auth.get_current_user)):
            return {"user_id": user_id}

        self.client = self.enterContext(TestClient(app))

    def test_signup_success_issues_a_valid_session_cookie(self):
        response = self.client.post(
            "/signup",
            data={"username": "test-user", "password": "test-password-123"},
            follow_redirects=False,
        )

        self.assertEqual(response.status_code, 303)
        self.assertTrue(response.cookies.get(auth.SESSION_COOKIE_NAME))
        set_cookie = response.headers["set-cookie"].lower()
        self.assertIn("httponly", set_cookie)
        self.assertIn("samesite=lax", set_cookie)
        self.assertEqual(
            self.client.get("/test/session-user").json(),
            {"user_id": 1},
        )

    def test_signup_rejects_short_password_without_creating_user(self):
        response = self.client.post(
            "/signup",
            data={"username": "test-user", "password": "short"},
            follow_redirects=False,
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("비밀번호는 8~128자여야 합니다.", response.text)
        with closing(db.connect()) as conn:
            user_count = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        self.assertEqual(user_count, 0)

    def test_signup_rejects_duplicate_username(self):
        first_response = self.client.post(
            "/signup",
            data={"username": "test-user", "password": "test-password-123"},
            follow_redirects=False,
        )
        self.assertEqual(first_response.status_code, 303)

        duplicate_response = self.client.post(
            "/signup",
            data={"username": "test-user", "password": "another-password-456"},
            follow_redirects=False,
        )

        self.assertEqual(duplicate_response.status_code, 400)
        self.assertIn("이미 사용 중인 아이디입니다.", duplicate_response.text)
        with closing(db.connect()) as conn:
            user_count = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        self.assertEqual(user_count, 1)
