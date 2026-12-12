import os
import unittest
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

from app import auth, db


class AuthSessionTests(unittest.TestCase):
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

    def _create_user(self):
        response = self.client.post(
            "/signup",
            data={"username": "test-user", "password": "test-password-123"},
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 303)
        self.client.cookies.clear()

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

    def test_signup_does_not_store_plaintext_password(self):
        password = "test-password-123"
        response = self.client.post(
            "/signup",
            data={"username": "test-user", "password": password},
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 303)

        with closing(db.connect()) as conn:
            row = conn.execute(
                "SELECT password_hash FROM users WHERE username = ?",
                ("test-user",),
            ).fetchone()

        self.assertIsNotNone(row)
        self.assertNotEqual(row["password_hash"], password)
        self.assertTrue(row["password_hash"].startswith("pbkdf2_sha256$"))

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

    def test_login_success_issues_a_valid_session_cookie(self):
        self._create_user()

        response = self.client.post(
            "/login",
            data={"username": "test-user", "password": "test-password-123"},
            follow_redirects=False,
        )

        self.assertEqual(response.status_code, 303)
        self.assertEqual(response.headers["location"], "/")
        self.assertTrue(response.cookies.get(auth.SESSION_COOKIE_NAME))
        set_cookie = response.headers["set-cookie"].lower()
        self.assertIn("httponly", set_cookie)
        self.assertIn("samesite=lax", set_cookie)
        self.assertEqual(
            self.client.get("/test/session-user").json(),
            {"user_id": 1},
        )
        with closing(db.connect()) as conn:
            row = conn.execute(
                "SELECT last_login_at FROM users WHERE username = ?",
                ("test-user",),
            ).fetchone()
        self.assertIsNotNone(row["last_login_at"])

    def test_login_rejects_invalid_credentials_without_session_cookie(self):
        self._create_user()

        credentials = [
            {"username": "test-user", "password": "wrong-password-123"},
            {"username": "unknown-user", "password": "test-password-123"},
        ]
        for credential in credentials:
            with self.subTest(username=credential["username"]):
                response = self.client.post(
                    "/login",
                    data=credential,
                    follow_redirects=False,
                )

                self.assertEqual(response.status_code, 400)
                self.assertIn(
                    "아이디 또는 비밀번호가 올바르지 않습니다.",
                    response.text,
                )
                self.assertNotIn("set-cookie", response.headers)
                with closing(db.connect()) as conn:
                    row = conn.execute(
                        "SELECT last_login_at FROM users WHERE username = ?",
                        ("test-user",),
                    ).fetchone()
                self.assertIsNone(row["last_login_at"])

    def test_logout_deletes_session_cookie(self):
        self._create_user()
        login_response = self.client.post(
            "/login",
            data={"username": "test-user", "password": "test-password-123"},
            follow_redirects=False,
        )
        self.assertEqual(login_response.status_code, 303)
        self.assertTrue(self.client.cookies.get(auth.SESSION_COOKIE_NAME))
        self.assertEqual(self.client.get("/test/session-user").status_code, 200)

        response = self.client.post("/logout", follow_redirects=False)

        self.assertEqual(response.status_code, 303)
        self.assertEqual(response.headers["location"], "/login")
        self.assertIn("max-age=0", response.headers["set-cookie"].lower())
        self.assertFalse(self.client.cookies.get(auth.SESSION_COOKIE_NAME))
        self.assertEqual(self.client.get("/test/session-user").status_code, 401)

    def test_unauthenticated_api_returns_standard_401_json(self):
        from app.main import app as main_app

        api_client = self.enterContext(TestClient(main_app))
        responses = {
            "POST /chat": api_client.post("/chat", json={"message": "test"}),
            "GET /api/me/chats": api_client.get("/api/me/chats"),
        }
        expected = {
            "error": "AUTH_REQUIRED",
            "message": "로그인이 필요합니다.",
        }

        for endpoint, response in responses.items():
            with self.subTest(endpoint=endpoint):
                self.assertEqual(response.status_code, 401)
                self.assertEqual(response.json(), expected)

    def test_auth_events_are_logged(self):
        with self.assertLogs(auth.log, level="INFO") as logs:
            self.client.post(
                "/signup",
                data={"username": "test-user", "password": "test-password-123"},
                follow_redirects=False,
            )
            self.client.post(
                "/signup",
                data={"username": "test-user", "password": "test-password-123"},
                follow_redirects=False,
            )
            self.client.post(
                "/signup",
                data={"username": "other-user", "password": "short"},
                follow_redirects=False,
            )
            self.client.post(
                "/login",
                data={"username": "test-user", "password": "test-password-123"},
                follow_redirects=False,
            )
            self.client.post("/logout", follow_redirects=False)

        self.assertEqual(
            [record.getMessage() for record in logs.records],
            [
                "signup_success user_id=1",
                "signup_fail reason=duplicate",
                "signup_fail reason=invalid",
                "login_success user_id=1",
                "logout",
            ],
        )

    def test_login_fail_log_has_no_username_or_password(self):
        self._create_user()
        password = "wrong-password-456"

        with self.assertLogs(auth.log, level="INFO") as logs:
            response = self.client.post(
                "/login",
                data={"username": "test-user", "password": password},
                follow_redirects=False,
            )

        self.assertEqual(response.status_code, 400)
        self.assertEqual([record.getMessage() for record in logs.records], ["login_fail"])
        for line in logs.output:
            self.assertNotIn(password, line)
            self.assertNotIn("test-user", line)
