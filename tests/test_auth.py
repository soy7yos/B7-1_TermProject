import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

from app import auth, db


class SignupSessionTests(unittest.TestCase):
    def test_signup_success_issues_a_valid_session_cookie(self):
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

        client = self.enterContext(TestClient(app))
        response = client.post(
            "/signup",
            data={"username": "test-user", "password": "test-password-123"},
            follow_redirects=False,
        )

        self.assertEqual(response.status_code, 303)
        self.assertTrue(response.cookies.get(auth.SESSION_COOKIE_NAME))
        set_cookie = response.headers["set-cookie"].lower()
        self.assertIn("httponly", set_cookie)
        self.assertIn("samesite=lax", set_cookie)
        self.assertEqual(client.get("/test/session-user").json(), {"user_id": 1})
