import base64
import hashlib
import hmac
import logging
import os
import sqlite3
from contextlib import closing
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response
from fastapi.templating import Jinja2Templates
from itsdangerous import BadSignature, URLSafeTimedSerializer

from app.db import connect

router = APIRouter()
# 아이디·비밀번호는 로그에 넣지 않는다 — 누가 어떤 결과였는지는 user_id·reason으로 충분하다
log = logging.getLogger(__name__)

BASE_DIR = Path(__file__).resolve().parent.parent
templates = Jinja2Templates(directory=BASE_DIR / "templates")

SESSION_COOKIE_NAME = "session"
SESSION_MAX_AGE_SECONDS = 60 * 60 * 24 * 7
SESSION_SALT = "b7-1-session"
PASSWORD_HASH_ITERATIONS = 600_000
MIN_USERNAME_LENGTH = 3
MAX_USERNAME_LENGTH = 32
MIN_PASSWORD_LENGTH = 8
MAX_PASSWORD_LENGTH = 128


class AuthenticationRequired(HTTPException):
    def __init__(self) -> None:
        super().__init__(status_code=401, detail="로그인이 필요합니다.")


def _session_serializer() -> URLSafeTimedSerializer:
    secret_key = os.environ.get("SESSION_SECRET_KEY")
    if not secret_key:
        raise RuntimeError("SESSION_SECRET_KEY is not configured")
    return URLSafeTimedSerializer(secret_key, salt=SESSION_SALT)


def _hash_password(password: str) -> str:
    salt = os.urandom(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        PASSWORD_HASH_ITERATIONS,
    )
    encoded_salt = base64.urlsafe_b64encode(salt).decode("ascii")
    encoded_digest = base64.urlsafe_b64encode(digest).decode("ascii")
    return f"pbkdf2_sha256${PASSWORD_HASH_ITERATIONS}${encoded_salt}${encoded_digest}"


def _verify_password(password: str, stored_hash: str) -> bool:
    try:
        algorithm, iterations_text, encoded_salt, encoded_digest = stored_hash.split("$")
        iterations = int(iterations_text)
        if algorithm != "pbkdf2_sha256" or iterations <= 0:
            return False
        salt = base64.urlsafe_b64decode(encoded_salt.encode("ascii"))
        expected_digest = base64.urlsafe_b64decode(encoded_digest.encode("ascii"))
    except (AttributeError, ValueError, UnicodeEncodeError):
        return False

    actual_digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        iterations,
    )
    return hmac.compare_digest(actual_digest, expected_digest)


def _render_auth_form(
    request: Request,
    mode: str,
    error: Optional[str] = None,
    username: str = "",
    status_code: int = 200,
) -> HTMLResponse:
    return templates.TemplateResponse(
        request,
        "login.html",
        {
            "mode": mode,
            "error": error,
            "username": username,
        },
        status_code=status_code,
    )


def _validate_credentials(username: str, password: str) -> Optional[str]:
    if not MIN_USERNAME_LENGTH <= len(username) <= MAX_USERNAME_LENGTH:
        return f"아이디는 {MIN_USERNAME_LENGTH}~{MAX_USERNAME_LENGTH}자여야 합니다."
    if not MIN_PASSWORD_LENGTH <= len(password) <= MAX_PASSWORD_LENGTH:
        return f"비밀번호는 {MIN_PASSWORD_LENGTH}~{MAX_PASSWORD_LENGTH}자여야 합니다."
    return None


def _set_session_cookie(
    request: Request,
    response: Response,
    user_id: int,
    serializer: URLSafeTimedSerializer,
) -> None:
    token = serializer.dumps(user_id)
    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=token,
        max_age=SESSION_MAX_AGE_SECONDS,
        httponly=True,
        secure=request.url.scheme == "https",
        samesite="lax",
        path="/",
    )


@router.get("/login", response_class=HTMLResponse)
async def login_page(request: Request):
    return _render_auth_form(request, "login")


@router.post("/login", response_class=HTMLResponse)
def login(
    request: Request,
    username: str = Form(...),
    password: str = Form(...),
):
    normalized_username = username.strip()
    if not normalized_username or not password or len(password) > MAX_PASSWORD_LENGTH:
        log.warning("login_fail")
        return _render_auth_form(
            request,
            "login",
            "아이디 또는 비밀번호가 올바르지 않습니다.",
            normalized_username,
            status_code=400,
        )

    with closing(connect()) as conn:
        row = conn.execute(
            "SELECT id, password_hash FROM users WHERE username = ?",
            (normalized_username,),
        ).fetchone()

    if row is None or not _verify_password(password, row["password_hash"]):
        log.warning("login_fail")
        return _render_auth_form(
            request,
            "login",
            "아이디 또는 비밀번호가 올바르지 않습니다.",
            normalized_username,
            status_code=400,
        )

    serializer = _session_serializer()
    response = RedirectResponse("/", status_code=303)
    _set_session_cookie(request, response, row["id"], serializer)

    with closing(connect()) as conn, conn:
        conn.execute(
            "UPDATE users SET last_login_at = strftime('%Y-%m-%dT%H:%M:%SZ', 'now') WHERE id = ?",
            (row["id"],),
        )

    log.info("login_success user_id=%s", row["id"])
    return response


@router.get("/signup", response_class=HTMLResponse)
async def signup_page(request: Request):
    return _render_auth_form(request, "signup")


@router.post("/signup", response_class=HTMLResponse)
def signup(
    request: Request,
    username: str = Form(...),
    password: str = Form(...),
):
    normalized_username = username.strip()
    validation_error = _validate_credentials(normalized_username, password)
    if validation_error:
        log.warning("signup_fail reason=invalid")
        return _render_auth_form(
            request,
            "signup",
            validation_error,
            normalized_username,
            status_code=400,
        )

    serializer = _session_serializer()
    try:
        with closing(connect()) as conn:
            with conn:
                cursor = conn.execute(
                    "INSERT INTO users (username, password_hash) VALUES (?, ?)",
                    (normalized_username, _hash_password(password)),
                )
                user_id = cursor.lastrowid
    except sqlite3.IntegrityError:
        log.warning("signup_fail reason=duplicate")
        return _render_auth_form(
            request,
            "signup",
            "이미 사용 중인 아이디입니다.",
            normalized_username,
            status_code=400,
        )

    response = RedirectResponse("/", status_code=303)
    _set_session_cookie(request, response, user_id, serializer)
    log.info("signup_success user_id=%s", user_id)
    return response


@router.post("/logout")
async def logout():
    log.info("logout")
    response = RedirectResponse("/login", status_code=303)
    response.delete_cookie(
        key=SESSION_COOKIE_NAME,
        path="/",
        httponly=True,
        samesite="lax",
    )
    return response


def get_current_user(request: Request) -> int:
    token = request.cookies.get(SESSION_COOKIE_NAME)
    if not token:
        raise AuthenticationRequired()

    try:
        user_id = _session_serializer().loads(
            token,
            max_age=SESSION_MAX_AGE_SECONDS,
        )
    except BadSignature:
        raise AuthenticationRequired() from None

    if not isinstance(user_id, int) or user_id <= 0:
        raise AuthenticationRequired()

    with closing(connect()) as conn:
        row = conn.execute("SELECT id FROM users WHERE id = ?", (user_id,)).fetchone()
    if row is None:
        raise AuthenticationRequired()

    return user_id
