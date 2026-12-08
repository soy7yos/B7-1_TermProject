import hashlib
import hmac
import os
import secrets
from pathlib import Path

from fastapi import APIRouter, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from itsdangerous import BadSignature, URLSafeTimedSerializer

from app.db import create_user, get_user_by_username

router = APIRouter()

BASE_DIR = Path(__file__).resolve().parent.parent
templates = Jinja2Templates(directory=BASE_DIR / "templates")

SESSION_COOKIE_NAME = "session"
SESSION_MAX_AGE = 60 * 60 * 24 * 14
PASSWORD_HASH_ITERATIONS = 600_000
PASSWORD_HASH_ALGORITHM = "pbkdf2_sha256"


def _session_serializer():
    secret_key = os.getenv("SESSION_SECRET_KEY")
    if not secret_key:
        raise RuntimeError("SESSION_SECRET_KEY must be configured")
    return URLSafeTimedSerializer(secret_key, salt="b7-1-auth-session")


def _hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, PASSWORD_HASH_ITERATIONS
    )
    return f"{PASSWORD_HASH_ALGORITHM}${PASSWORD_HASH_ITERATIONS}${salt.hex()}${digest.hex()}"


def _verify_password(password: str, password_hash: str) -> bool:
    try:
        algorithm, iterations, salt_hex, digest_hex = password_hash.split("$", 3)
        if algorithm != PASSWORD_HASH_ALGORITHM or int(iterations) != PASSWORD_HASH_ITERATIONS:
            return False
        expected_digest = bytes.fromhex(digest_hex)
        actual_digest = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            bytes.fromhex(salt_hex),
            PASSWORD_HASH_ITERATIONS,
        )
    except (TypeError, ValueError):
        return False
    return hmac.compare_digest(actual_digest, expected_digest)


def _set_session_cookie(
    response, request: Request, user_id: int, serializer: URLSafeTimedSerializer
):
    token = serializer.dumps({"user_id": user_id})
    response.set_cookie(
        SESSION_COOKIE_NAME,
        token,
        max_age=SESSION_MAX_AGE,
        httponly=True,
        secure=request.url.scheme == "https",
        samesite="lax",
        path="/",
    )


def get_current_user(request: Request) -> int:
    token = request.cookies.get(SESSION_COOKIE_NAME)
    if not token:
        raise HTTPException(status_code=401, detail="로그인이 필요합니다.")

    try:
        payload = _session_serializer().loads(token, max_age=SESSION_MAX_AGE)
    except BadSignature:
        raise HTTPException(status_code=401, detail="로그인이 필요합니다.") from None

    user_id = payload.get("user_id") if isinstance(payload, dict) else None
    if not isinstance(user_id, int) or isinstance(user_id, bool) or user_id < 1:
        raise HTTPException(status_code=401, detail="로그인이 필요합니다.")
    return user_id


@router.get("/login", response_class=HTMLResponse)
def login_page(request: Request):
    return templates.TemplateResponse(request, "login.html")


@router.post("/login")
def login(request: Request, username: str = Form(...), password: str = Form(...)):
    user = get_user_by_username(username.strip())
    if user is None or not _verify_password(password, user["password_hash"]):
        return templates.TemplateResponse(
            request,
            "login.html",
            {"error": "아이디 또는 비밀번호가 올바르지 않습니다."},
            status_code=401,
        )

    serializer = _session_serializer()
    response = RedirectResponse("/", status_code=303)
    _set_session_cookie(response, request, user["id"], serializer)
    return response


@router.get("/signup", response_class=HTMLResponse)
def signup_page(request: Request):
    return templates.TemplateResponse(request, "signup.html")


@router.post("/signup")
def signup(request: Request, username: str = Form(...), password: str = Form(...)):
    username = username.strip()
    if not username:
        return templates.TemplateResponse(
            request, "signup.html", {"error": "아이디를 입력해 주세요."}, status_code=400
        )
    if len(password) < 8:
        return templates.TemplateResponse(
            request,
            "signup.html",
            {"error": "비밀번호는 8자 이상 입력해 주세요."},
            status_code=400,
        )

    serializer = _session_serializer()
    user_id = create_user(username, _hash_password(password))
    if user_id is None:
        return templates.TemplateResponse(
            request,
            "signup.html",
            {"error": "이미 사용 중인 아이디입니다."},
            status_code=409,
        )

    response = RedirectResponse("/", status_code=303)
    _set_session_cookie(response, request, user_id, serializer)
    return response


@router.post("/logout")
def logout(request: Request):
    response = RedirectResponse("/login", status_code=303)
    response.delete_cookie(
        SESSION_COOKIE_NAME,
        path="/",
        secure=request.url.scheme == "https",
        httponly=True,
        samesite="lax",
    )
    return response
