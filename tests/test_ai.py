import asyncio
import json
import os
import unittest
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from fastapi import FastAPI
from fastapi.testclient import TestClient
from google.genai import Client
from google.genai.models import AsyncModels

try:
    import httpx2 as http
except ImportError:
    import httpx as http

from app import ai, chat, db
from app.auth import get_current_user


class AskAITests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.enterContext(patch.dict(os.environ, {"GEMINI_API_KEY": "test-key"}))
        self.requests = []
        self.response = http.Response(
            200,
            json={"candidates": [{"content": {"parts": [{"text": "테스트 답변"}]}}]},
        )
        self.client = self.enterContext(
            patch.object(ai.genai, "Client", side_effect=self.client_with_mock_transport)
        )

    def client_with_mock_transport(self, **kwargs):
        kwargs["http_options"].async_client_args = {
            "transport": http.MockTransport(self.handle_request),
        }
        return Client(**kwargs)

    async def handle_request(self, request):
        self.requests.append(request)
        return self.response

    async def test_returns_answer_and_sends_history_in_order(self):
        with (
            self.assertLogs(ai.logger, level="INFO") as logs,
            patch.object(
                AsyncModels,
                "generate_content",
                autospec=True,
                side_effect=AsyncModels.generate_content,
            ) as generate_content,
        ):
            answer = await ai.ask_ai([("이전 질문", "이전 답변")], "새 질문")

        self.assertEqual(answer, "테스트 답변")
        config = generate_content.call_args.kwargs["config"]
        self.assertEqual(config.system_instruction, ai.SUPPLEMENT_SYSTEM_INSTRUCTION)
        self.assertEqual(len(self.requests), 1)
        request = self.requests[0]
        self.assertEqual(request.headers["x-goog-api-key"], "test-key")
        self.assertEqual(json.loads(request.content)["contents"], [
            {"role": "user", "parts": [{"text": "이전 질문"}]},
            {"role": "model", "parts": [{"text": "이전 답변"}]},
            {"role": "user", "parts": [{"text": "새 질문"}]},
        ])
        start, success = [record.getMessage() for record in logs.records]
        self.assertEqual(start, "ai_call_start")
        self.assertRegex(success, r"^ai_call_success latency_ms=\d+\.\d+$")

    async def test_quota_error_is_busy_and_is_not_retried(self):
        self.response = http.Response(429, json={"error": {"code": 429}})
        with self.assertLogs(ai.logger, level="INFO") as logs:
            with self.assertRaises(ai.AIBusy) as raised:
                await ai.ask_ai([], "새 질문")

        self.assertEqual((raised.exception.status_code, raised.exception.error), (429, "AI_BUSY"))
        self.assertIn("1분 뒤 다시", raised.exception.message)
        self.assertEqual(len(self.requests), 1)
        start, failure = logs.records
        self.assertEqual(start.getMessage(), "ai_call_start")
        self.assertRegex(
            failure.getMessage(),
            r"^ai_call_failure error=AI_BUSY cause=ClientError latency_ms=\d+\.\d+$",
        )
        self.assertFalse(failure.exc_info)

    async def test_server_error_is_ai_error_and_is_not_retried(self):
        self.response = http.Response(503, json={"error": {"code": 503}})
        with self.assertLogs(ai.logger, level="WARNING") as logs:
            with self.assertRaises(ai.AIError) as raised:
                await ai.ask_ai([], "새 질문")

        self.assertEqual((raised.exception.status_code, raised.exception.error), (502, "AI_ERROR"))
        self.assertEqual(len(self.requests), 1)
        [failure] = logs.records
        self.assertRegex(
            failure.getMessage(),
            r"^ai_call_failure error=AI_ERROR cause=ServerError latency_ms=\d+\.\d+$",
        )
        self.assertTrue(failure.exc_info)

    async def test_upstream_timeout_is_not_retried(self):
        self.response = http.Response(504, json={"error": {"code": 504}})
        with self.assertRaises(ai.AITimeout) as raised:
            await ai.ask_ai([], "새 질문")

        self.assertEqual((raised.exception.status_code, raised.exception.error), (504, "AI_TIMEOUT"))
        self.assertEqual(len(self.requests), 1)

    async def test_deadline_cancels_the_pending_request(self):
        cancelled = asyncio.Event()

        async def stall(request):
            self.requests.append(request)
            try:
                await asyncio.Future()
            finally:
                cancelled.set()

        self.assertEqual(ai.TIMEOUT_SECONDS, 30)
        with patch.object(self, "handle_request", stall), patch.object(ai, "TIMEOUT_SECONDS", 0.1):
            with self.assertRaises(ai.AITimeout) as raised:
                await asyncio.wait_for(ai.ask_ai([], "새 질문"), timeout=2)

        self.assertEqual((raised.exception.status_code, raised.exception.error), (504, "AI_TIMEOUT"))
        self.assertTrue(cancelled.is_set())
        self.assertEqual(len(self.requests), 1)

    async def test_empty_answer_is_ai_error(self):
        self.response = http.Response(200, json={"candidates": []})
        with self.assertRaises(ai.AIError) as raised:
            await ai.ask_ai([], "새 질문")

        self.assertEqual((raised.exception.status_code, raised.exception.error), (502, "AI_ERROR"))

    async def test_missing_key_is_ai_error_without_sending_a_request(self):
        os.environ.pop("GEMINI_API_KEY")
        with self.assertRaises(ai.AIError) as raised:
            await ai.ask_ai([], "새 질문")

        self.assertEqual((raised.exception.status_code, raised.exception.error), (502, "AI_ERROR"))
        self.client.assert_not_called()


class ChatAIErrorTests(unittest.TestCase):
    def test_returns_error_json_and_only_saves_successful_chats(self):
        folder = self.enterContext(TemporaryDirectory())
        self.enterContext(patch.object(db, "DB_PATH", Path(folder) / "test.db"))
        db.init_db()
        with closing(db.connect()) as conn, conn:
            conn.execute(
                "INSERT INTO users (id, username, password_hash) VALUES (?, ?, ?)",
                (1, "test-user", "unused-test-hash"),
            )

        app = FastAPI()
        app.dependency_overrides[get_current_user] = lambda: 1
        app.include_router(chat.router)
        client = self.enterContext(TestClient(app))
        for error_type, status, code in (
            (ai.AITimeout, 504, "AI_TIMEOUT"),
            (ai.AIBusy, 429, "AI_BUSY"),
            (ai.AIError, 502, "AI_ERROR"),
        ):
            with self.subTest(code=code):
                error = error_type()
                with patch.object(chat, "ask_ai", side_effect=error):
                    response = client.post("/chat", json={"message": "실패할 질문"})
                self.assertEqual(response.status_code, status)
                self.assertEqual(response.json(), {"error": code, "message": str(error)})
                self.assertEqual(db.get_chats(1), [])

        with patch.object(chat, "ask_ai", return_value="테스트 답변"):
            response = client.post("/chat", json={"message": "새 질문"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"answer": "테스트 답변", "conversation_id": 1})
        self.assertEqual(db.get_chats(1, 1)[0]["question"], "새 질문")
        # 운영 기록은 실패 3번 + 성공 1번 모두 남는다
        with closing(db.connect()) as conn:
            statuses = [r[0] for r in conn.execute("SELECT status FROM chat_requests ORDER BY id")]
        self.assertEqual(statuses, ["AI_TIMEOUT", "AI_BUSY", "AI_ERROR", "ok"])
