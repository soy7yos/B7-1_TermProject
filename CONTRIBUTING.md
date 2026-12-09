# 협업 규칙 (CONTRIBUTING)

## 처음 합류할 때
1. GitHub 초대 메일 수락 (안 하면 리뷰 승인이 안 된다)
2. `git clone https://github.com/soy7yos/B7-1_TermProject.git` → `cd B7-1_TermProject` → `git switch develop`
3. 가상환경 — Windows `python -m venv .venv` → `.venv\Scripts\activate` / Mac `python3 -m venv .venv` → `source .venv/bin/activate`
4. `pip install -r requirements.txt`
5. `.env.example`을 복사해 `.env`를 만들고 값을 채운다 — `GEMINI_API_KEY`는 Google AI Studio, `SESSION_SECRET_KEY`는 `python -c "import secrets; print(secrets.token_hex(32))"` 결과
6. `uvicorn app.main:app --reload` → `http://127.0.0.1:8000/docs`에서 POST /chat이 답하는지 확인
7. 아래 API 약속과 내 이슈를 읽는다. AI 코딩 도구는 `AGENTS.md`(Claude Code는 `CLAUDE.md` → 같은 내용)를 자동으로 읽는다
8. `git switch -c feature/<기능>`으로 시작 → 내 파일만 고치고 develop으로 PR

## 브랜치
- `main` — 배포본. 직접 push 금지, `develop`에서 릴리스 PR로만 들어온다(팀장 머지)
- `develop` — 개발 통합본. 직접 push 금지
- `feature/<기능>` — 작업 브랜치. `develop`에서 따서 `develop`으로 PR (예: `feature/chat-ui`, `feature/ai-call`, `feature/auth`)

## 작업 흐름
1. 내 이슈 확인 → `git switch develop && git pull`
2. `git switch -c feature/<기능>`
3. 작게 커밋 → `git push -u origin feature/<기능>`
4. GitHub에서 `develop`으로 PR, 템플릿 채우기, 본문에 `refs #내이슈번호` (이슈는 사람마다 하나라 PR 여러 개가 같은 이슈를 가리킨다. 내 마지막 PR만 `closes`)
5. 팀원 1명 승인 → **승인한 사람이 머지**(작성자가 해도 된다) → 브랜치 삭제

### 최신 코드 받기 (작업하러 앉을 때마다)
- `git switch develop && git pull` — 새 브랜치를 만들 때만이 아니라 작업을 시작할 때마다
- 내 브랜치에서 이어서 작업 중이면 그다음 `git switch feature/<기능>` → `git merge develop`
- PR에 `Update branch` 버튼이 뜨면 develop이 앞서간 것이다 → 눌러서 맞춘 뒤 머지

### `app/chat.py`는 순서대로
여러 명이 고치는 파일이라 동시에 PR을 열지 않는다. 앞 PR이 머지되면 위 "최신 코드 받기"를 하고 시작한다.
1. 허연진 — 입력 검증
2. 이동현 — 문맥(history)·AI 오류 응답

## 커밋 메시지
`<prefix>: <무엇을 바꿨는지 한 줄>`

| prefix | 언제 |
|---|---|
| `feat` | 기능 추가 |
| `fix` | 버그 수정 |
| `docs` | 문서 |
| `refactor` | 동작은 같고 코드 정리 |
| `test` | 테스트 추가·수정 |
| `chore` | 설정·의존성 |

- 좋은 예: `feat: 1000자 초과 질문에 안내 문구 반환`
- 안 되는 예: `update`, `fix`, `wip`, `수정` — 무엇을 바꿨는지 안 보이면 유의미한 커밋으로 안 친다
- 기능 하나를 커밋 하나에 몰지 않는다 (각자 10회 이상)

## 리뷰
기본 짝:

| PR 작성 | 리뷰 |
|---|---|
| 강소연 | 허연진 |
| 허연진 | 강소연 |
| 이동현 | 이열형 |
| 이열형 | 이동현 |

- 기본 짝이 바쁘면 그 PR 다음에 이어서 작업할 사람이 리뷰해도 된다
- 승인한 사람이 바로 머지해도 된다. 충돌이 나면 머지하지 말고 작성자에게 알린다
- 리뷰는 "읽고 설명할 수 있나"까지 본다.

## API 약속 (이걸 보고 각자 바로 시작 — 바꾸려면 PR로)
- 페이지: `GET /` 채팅(로그인 필요) · `GET·POST /login` · `GET·POST /signup` · `POST /logout`
- `POST /chat` — 요청 `{"message": "..."}` → 200 `{"answer": "..."}`
  - 400 `{"error": "EMPTY_INPUT" | "TOO_LONG", "message": "안내 문장"}`
  - 401 로그인 안 함 · 504 `AI_TIMEOUT` · 429 `AI_BUSY`(무료 한도 초과, "1분 뒤 다시") · 502 `AI_ERROR` · 500 `DB_ERROR` — 모두 `{"error", "message"}` 모양
  - 자동 재시도는 하지 않는다 — 실패한 질문은 저장되지 않으니 사용자가 다시 보내면 된다
- `GET /api/me/chats` → `[{"question", "answer", "created_at"}, ...]` (최신순)
  - `created_at`은 UTC, `2026-12-07T05:00:00Z` 형식(DB 기본값이 이 모양). 화면에선 `new Date(created_at).toLocaleString('ko-KR')`
- 함수
  - `get_current_user(request) -> user_id` — 처음엔 임시로 1 반환, D가 교체
  - `async def ask_ai(history, message) -> str` — 부를 땐 `await ask_ai(...)`. `history`는 `[(질문, 답), ...]`. 처음엔 고정 문장 반환, C가 교체. 실패 시 `AITimeout` / `AIBusy` / `AIError` 예외
    - 동기 호출을 쓰면 AI를 기다리는 동안 서버 전체가 멈춘다 → Gemini도 `client.aio`(비동기)로 부른다
  - `save_chat(user_id, question, answer)` · `get_chats(user_id, limit=None)` — A
- 테이블: `users(id, username, password_hash, created_at)` · `chats(id, user_id → users.id, question, answer, created_at)`
- 기능마다 라우터 파일을 따로 두고 `main.py`는 등록만 한다 (충돌 방지)
- 화면에 사용자 입력·챗봇 답을 넣을 땐 `textContent`만 쓴다 (`innerHTML` 금지 — XSS)

## OS가 달라도 맞추는 것
- 실행: Windows `python`, Mac `python3`
- 가상환경: Windows `.venv\Scripts\activate`, Mac `source .venv/bin/activate`
- 파일 열 때 항상 `encoding="utf-8"`, 경로는 `pathlib`
- 줄바꿈은 `.gitattributes`가 맞춘다 — 건드리지 않는다
- 라이브러리 추가 시 `requirements.txt`도 같은 PR에서 고친다

## 민감정보
- `.env`는 절대 커밋하지 않는다. `.env.example`을 복사해 각자 만든다
- 키 이름: `GEMINI_API_KEY`, `SESSION_SECRET_KEY`
- `*.db` 파일도 커밋하지 않는다 — 각자 로컬에서 생성
- Gemini 무료 등급이므로 실제 개인정보는 입력하지 않는다
