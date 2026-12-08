import asyncio
import logging
import os
from time import perf_counter

from google import genai
from google.genai import errors, types

logger = logging.getLogger("uvicorn.error").getChild(__name__)

MODEL = "gemini-3.5-flash-lite"
TIMEOUT_SECONDS = 30


class AIError(Exception):
    status_code = 502
    error = "AI_ERROR"
    message = "AI 답변을 가져오지 못했습니다. 다시 시도해 주세요."

    def __init__(self) -> None:
        super().__init__(self.message)


class AITimeout(AIError):
    status_code = 504
    error = "AI_TIMEOUT"
    message = "AI 응답 시간이 초과되었습니다. 다시 시도해 주세요."


class AIBusy(AIError):
    status_code = 429
    error = "AI_BUSY"
    message = "AI 사용 한도를 초과했습니다. 1분 뒤 다시 시도해 주세요."


async def ask_ai(history: list[tuple[str, str]], message: str) -> str:
    started_at = perf_counter()
    logger.info("ai_call_start")

    try:
        api_key = os.environ["GEMINI_API_KEY"]
        contents = []
        for question, answer in history:
            contents.append(types.Content(role="user", parts=[types.Part(text=question)]))
            contents.append(types.Content(role="model", parts=[types.Part(text=answer)]))
        contents.append(types.Content(role="user", parts=[types.Part(text=message)]))

        options = types.HttpOptions(retry_options=types.HttpRetryOptions(attempts=1))
        with genai.Client(api_key=api_key, http_options=options) as client:
            async with client.aio:
                response = await asyncio.wait_for(
                    client.aio.models.generate_content(model=MODEL, contents=contents),
                    timeout=TIMEOUT_SECONDS,
                )
        answer = response.text
        if not answer or not answer.strip():
            raise ValueError("Gemini returned an empty answer")
    except asyncio.CancelledError:
        logger.info(
            "ai_call_failure reason=cancelled latency_ms=%.1f",
            (perf_counter() - started_at) * 1000,
        )
        raise
    except Exception as exc:
        if isinstance(exc, asyncio.TimeoutError):
            failure = AITimeout()
        elif isinstance(exc, errors.APIError) and exc.code == 429:
            failure = AIBusy()
        elif isinstance(exc, errors.APIError) and exc.code in (408, 504):
            failure = AITimeout()
        else:
            failure = AIError()
        logger.warning(
            "ai_call_failure error=%s latency_ms=%.1f",
            failure.error,
            (perf_counter() - started_at) * 1000,
        )
        raise failure from None

    logger.info("ai_call_success latency_ms=%.1f", (perf_counter() - started_at) * 1000)
    return answer
