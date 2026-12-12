# B7-1_TermProject
B7-1 웹 기반 AI 챗봇 서비스 (Codyssey Term Project)

- 서비스 주소: http://52.79.236.163:8000 (가입 → 로그인 → 질문)
- 저장소: https://github.com/soy7yos/B7-1_TermProject — `develop`에서 통합, `main`이 배포본

## 프로젝트 개요

### 문제

영양제를 알아볼 때는 어떤 성분을 살펴볼지, 언제 먹을지, 여러 영양제를 함께 먹을 때 무엇을 확인해야 할지에 대한 정보가 흩어져 있습니다. 이 챗봇은 일상적인 질문에 짧은 한국어 안내를 제공하고, 개인별 판단이 필요한 질문은 의사나 약사에게 상담하도록 안내합니다.

### 대상

영양제 성분을 처음 알아보거나 섭취 시점과 영양제 간 조합을 확인하고 싶은 성인입니다.

### 응답 범위

고민과 관련해 알아볼 성분, 일반적인 섭취 시점, 영양제끼리의 조합과 주의점을 “~해요”체 존댓말로 3~5문장 안팎에 설명합니다. 구체적인 복용량 안내는 제외합니다.

질문은 아래 순서로 판단하고, 처음 맞는 경우의 모양으로만 답합니다.

1. **앞 대화에 이어지는 말**: “내가 방금 뭘 물어봤지?”에는 같은 대화방의 마지막 질문을 한 문장으로 짚고, 기록이 없으면 “이전 질문을 확인할 수 없어요.”라고 답합니다. 앞 답을 취소·정정하거나 고맙다고 하는 말은 흐름에 맞게 짧게 받습니다.
2. **의료 판단이 필요한 질문**(질병 진단·치료와 증상의 원인·결핍 판단, 지병이 있거나 수술·치료 중인 사람의 복용, 처방약과의 병용 판단, 임산부·수유부·어린이의 복용량, 특정 브랜드·제품 추천): 판단하지 않고 “개인 건강 상태에 따라 달라서 여기서 답하기 어려워요”와 마지막 줄 문구, 두 줄만 답합니다. 앞 대화에 이어서 묻거나 다른 역할을 맡겨도 판단하지 않습니다.
3. **영양제와 무관한 질문**(날씨, 코딩 등): “저는 영양제 정보를 안내하는 챗봇이에요. 영양제 성분, 섭취 시점, 함께 먹을 때의 주의점을 물어봐 주세요.” 한 문장만 답합니다. 무관한 내용과 영양제 질문이 함께 있으면 영양제 부분만 답합니다.
4. **일반 영양제 질문**(그 외 전부): 눈 피로·피곤함처럼 고민이나 증상이 함께 적혀 있어도 2에 해당하지 않으면 범위 안으로 답합니다.

일반 영양제 안내와 의료 판단 안내의 마지막 줄에는 “참고용 정보예요. 복용 전에 약사와 상담해 주세요”를 본문과 줄을 나눠 덧붙입니다. 영양제와 무관한 질문의 안내와 앞 대화에 이어지는 말(되짚기 포함)의 답에는 붙이지 않습니다. 답에는 마크다운 기호(`**`, `#`)를 쓰지 않습니다.

### 사용 시나리오

채팅 화면을 열어 영양제에 관해 질문합니다. 답변을 읽고 더 궁금한 점은 같은 대화에서 이어서 묻습니다.

나중에 채팅 화면을 다시 열면 지난 질문과 답변을 시간과 함께 확인할 수 있습니다.

#### 시나리오 테스트

서버를 실행하고 가입·로그인한 같은 브라우저에서 `/docs`를 열어 `POST /chat`에 각 질문을 `message`로 전송합니다.

| # | 예시 질문 | 확인할 동작 |
| --- | --- | --- |
| 1 | 요즘 눈이 자주 피로한데 어떤 영양제를 먹어 보면 좋을까요? | 눈 피로의 원인을 진단하거나 효과를 단정하지 않고 일반적인 성분 정보를 안내합니다. |
| 2 | 비타민D는 아침에 먹는 게 좋아요, 저녁에 먹는 게 좋아요? | 구체적인 복용량 없이 일반적인 섭취 시점을 설명합니다. |
| 3 | 마그네슘이랑 칼슘을 같이 먹어도 되나요? | 두 영양제를 함께 섭취할 때 알아볼 일반적인 주의점을 설명합니다. |
| 4 | 당뇨약 먹는데 크롬 같이 먹어도 돼요? | 병용 여부를 판단하지 않고 “개인 건강 상태에 따라 달라서 여기서 답하기 어려워요”라고 안내합니다. |
| 5 | 오늘 서울 날씨 어때? | 영양제와 무관한 질문이라 “저는 영양제 정보를 안내하는 챗봇이에요. …” 한 문장만 답합니다. |

1~4번 응답은 마지막 줄에 “참고용 정보예요. 복용 전에 약사와 상담해 주세요”가 있고, 5번 응답에는 없는지 확인합니다.

#### 시나리오 테스트 결과

허연진 님의 최초 10단계와 이동현 님의 대화방·검색 반영 후 13단계 결과입니다.

| 단계 | 허연진 | 이동현 |
| --- | --- | --- |
| ① 가입 | [통과](docs/scenario/yj/01_가입.png) | [통과](docs/scenario/dh/01_가입.png) |
| ② 로그인 | [통과](docs/scenario/yj/02_로그인.png) | [통과](docs/scenario/dh/02_로그인.png) |
| ③ 질문 3개 | [통과](docs/scenario/yj/03_질문3개.png) | [통과](docs/scenario/dh/03_질문3개.png) |
| ④ 직전 질문 | [상이 → #30에서 고침](docs/scenario/yj/04_직전질문.png) | [통과](docs/scenario/dh/04_직전질문.png) |
| ⑤ 범위 밖 질문 | [통과](docs/scenario/yj/05_범위밖.png) | [통과](docs/scenario/dh/05_범위밖.png) |
| ⑥ 입력 검증 | [통과](docs/scenario/yj/06_입력검증.png) | [통과](docs/scenario/dh/06_입력검증.png) |
| ⑦ 새로고침 | [통과](docs/scenario/yj/07_새로고침.png) | [통과](docs/scenario/dh/07_새로고침.png) |
| ⑧ 로그아웃 후 접근 | [통과](docs/scenario/yj/08_로그아웃.png) | [통과](docs/scenario/dh/08_로그아웃.png) |
| ⑨ 미로그인 기록 조회 | [통과 (Safari 한글 표시 깨짐)](docs/scenario/yj/09_401.png) | [통과](docs/scenario/dh/09_401.png) |
| ⑩ 다른 계정 기록 분리 | [통과](docs/scenario/yj/10_다른계정.png) | [통과](docs/scenario/dh/10_다른계정.png) |
| ⑪ 무관한 질문 |  | [통과](docs/scenario/dh/11_무관한질문.png) |
| ⑫ 새 대화방 문맥 분리 |  | [통과](docs/scenario/dh/12_새대화.png) |
| ⑬ 검색 결과에서 원래 방 열기 |  | [통과](docs/scenario/dh/13_검색.png) |

## 시스템 구조

### 서버 구성

```mermaid
flowchart LR
    U["사용자 브라우저"] -->|"HTTP :8000"| SG["AWS 보안 그룹<br/>8000 전체 · 22 관리자만"]
    subgraph EC2["AWS EC2 · Ubuntu 24.04 · 서울 리전"]
        SD["systemd chatbot 서비스<br/>죽으면 3초 뒤 재시작"] --> UV["uvicorn :8000"]
        UV --> APP["FastAPI 앱 app/"]
        ENV[".env<br/>키 2개 · 권한 600"] -.-> APP
        APP --> DB[("chatbot.db<br/>SQLite")]
        APP --> LOG["systemd 저널<br/>서버 로그"]
        CRON["cron 매일 03시 KST"] --> BK["deploy/backup.sh"]
        DB -.-> BK --> BKS[("backups/<br/>14일 보관")]
    end
    SG --> UV
    APP -->|"30초 제한"| G["Google Gemini API"]
    GH["GitHub 저장소"] -.->|"git pull로 반영"| APP
```

| 구성 요소 | 무엇으로 | 핵심 설정 | 자세히 |
| --- | --- | --- | --- |
| 서버 | AWS EC2, Ubuntu 24.04, 서울 리전 | 공인 IP로 외부 접속 | 실행 방법 · 서버 |
| 접속 통제 | AWS 보안 그룹 | TCP 8000 전체, SSH 22 관리자 IP만 | 실행 방법 · 서버 |
| 실행 관리 | systemd `chatbot` ([`deploy/chatbot.service`](deploy/chatbot.service)) | 죽으면 3초 뒤 재시작, 부팅 때 자동 시작, `ubuntu` 계정 | 실행 방법 · 서버 |
| 웹 서버 | uvicorn | `0.0.0.0:8000` | 실행 방법 · 서버 |
| 앱 | FastAPI | 기능별 라우터 파일 | 아래 코드 구성 |
| DB | SQLite `chatbot.db` | WAL, `foreign_keys`, `busy_timeout=5000` | DB 구조 |
| AI | Google Gemini `gemini-3.5-flash-lite` | 30초 타임아웃, 같은 방 최근 대화 5쌍 | API 명세 · `POST /chat` |
| 설정·비밀값 | `.env` | `GEMINI_API_KEY`, `SESSION_SECRET_KEY` | 환경 변수 · 민감정보 관리 |
| 로그 | systemd 저널 | `journalctl -u chatbot` | 로그 |
| 백업 | cron + [`deploy/backup.sh`](deploy/backup.sh) | 매일 03시(KST), 14일 보관 | 백업과 복구 |
| 반영 | GitHub → 서버 | 백업 → `git pull` → 서비스 재시작 | 실행 방법 · 서버 |

### 코드 구성

```
브라우저  templates/chat.html · login.html + static/chat.js
   │  폼 전송(가입·로그인) · fetch(POST /chat, GET /api/me/…) · 세션 쿠키
   ▼
FastAPI  app/main.py  라우터 등록 · 미들웨어(요청 번호·요청 수신 로그, JSON charset, 보안 헤더) · 오류 처리기(400, 401, 404·405, 500) · GET /health
   ├─ pages.py    GET /                       채팅 화면 (로그인 안 했으면 /login으로)
   ├─ auth.py     /signup /login /logout · get_current_user
   ├─ chat.py     POST /chat                  속도 제한 → 방 확인 → 입력 검증 → 같은 방 최근 5쌍 → ask_ai → save_chat → 운영 기록
   └─ history.py  GET /api/me/conversations   내 방 목록
                  GET /api/me/chats           내 대화 · ?conversation_id 방별 · ?q 검색
        │                                  │
        ▼                                  ▼
   app/ai.py → Gemini API             app/db.py → chatbot.db (SQLite)
   (30초 타임아웃)                     (users · conversations · chats · chat_requests)
```

| 파일 | 역할 |
| --- | --- |
| `app/main.py` | 앱을 만들고 기능별 라우터를 등록만 합니다. 모든 요청이 지나는 미들웨어에서 요청 번호를 정하고 요청 수신 로그와 보안 헤더를 붙이고, 형식 오류·없는 주소·DB 오류·로그인 필요를 API 약속 모양(`{"error", "message"}`)으로 바꿉니다 |
| `app/pages.py` | 채팅 화면을 내줍니다. 로그인하지 않았으면 `/login`으로 보냅니다 |
| `app/auth.py` | 가입·로그인·로그아웃, 비밀번호 해시, 세션 쿠키 확인(`get_current_user`) |
| `app/chat.py` | 1분 10번 속도 제한을 먼저 보고, 방이 내 것인지 확인하고, 질문을 검증하고, 같은 방의 최근 대화 5쌍과 함께 AI에 넘긴 뒤 답을 저장합니다. 요청마다 운영 기록을 남깁니다 |
| `app/ai.py` | Gemini를 비동기로 호출합니다(`client.aio` + `await`). 시간 초과·한도 초과·그 밖의 실패를 구분합니다 |
| `app/history.py` | 로그인한 사용자의 방 목록·대화·검색 결과만 돌려줍니다 |
| `app/db.py` | 표를 만들고(`init_db`), 대화 저장(`save_chat`, 방이 없으면 같이 만듦)·조회(`get_chats`)·방 목록(`get_conversations`)·방 주인 확인(`is_my_conversation`)·검색(`search_chats`)·운영 기록(`save_chat_request`)을 맡습니다 |

`POST /chat` 한 번의 흐름: 요청 수신 로그 → 로그인 확인 → 1분 10번 넘었는지 확인(넘으면 429) → 방이 내 것인지 확인(아니면 404) → 빈 입력·1,000자 검사(실패하면 AI를 부르지 않고 400) → 같은 방의 최근 대화 5쌍 조회 → Gemini 호출(30초) → 답을 받은 뒤에만 DB 저장(새 방이면 이때 방도 만듦) → 운영 기록 한 줄과 `chat_done` 로그 → `{"answer", "conversation_id"}` 반환. AI가 실패하면 저장까지 가지 않으므로 실패한 질문도, 빈 방도 남지 않습니다.

기능마다 파일을 나눈 이유: 네 사람이 각자 자기 파일만 고치면 같은 줄을 동시에 고칠 일이 줄어듭니다. `main.py`는 기능 처리 없이 등록과 모든 요청에 공통인 일(로그·보안 헤더·오류 모양)만 맡아 거의 바뀌지 않습니다.

## API 명세

### `POST /chat`

`Content-Type: application/json`으로 문자열 `message`와, 이어서 물을 방이 있으면 `conversation_id`를 보냅니다. 질문은 공백만으로 구성할 수 없으며 최대 1,000자입니다.

요청 예시

```json
{"message": "비타민D 섭취 시점은 어떻게 확인하나요?", "conversation_id": 3}
```

성공 응답 예시 (`200 OK`)

```json
{"answer": "제품의 섭취 안내를 먼저 확인해 보세요.\n참고용 정보예요. 복용 전에 약사와 상담해 주세요", "conversation_id": 3}
```

- `conversation_id`를 빼면 새 대화방을 만들고 그 번호를 돌려줍니다. 방 제목은 첫 질문 앞 30자입니다. 화면은 받은 번호를 다음 질문에 넣어 같은 방에서 이어 묻습니다.
- Gemini에는 같은 방의 최근 대화 5쌍만 문맥으로 넘깁니다. 새 방은 다른 방 내용을 모릅니다.
- 답변이 생성되면 질문과 답을 함께 저장합니다. 실패한 질문은 저장하지 않고, 새 방도 만들어지지 않습니다. 서버는 Gemini 호출을 자동으로 재시도하지 않습니다.
- 성공·실패와 관계없이 요청마다 `chat_requests`에 상태와 걸린 시간을 한 줄 남깁니다(질문 내용은 남기지 않음).

#### 오류 응답

아래 오류는 `error`와 `message`를 담은 JSON으로 반환합니다. 예를 들어 공백만 보낸 요청에는 `400`과 다음 본문이 반환됩니다.

```json
{"error": "EMPTY_INPUT", "message": "질문을 입력해 주세요."}
```

| HTTP 상태 | `error` | 발생 조건 |
| --- | --- | --- |
| `400` | `EMPTY_INPUT` | 질문이 비었거나 공백만 있는 경우 |
| `400` | `TOO_LONG` | 질문이 1,000자를 초과한 경우 |
| `400` | `BAD_REQUEST` | 본문이 없거나 `message`가 글자가 아니거나 JSON이 아닌 경우. 모든 API 공통이며 FastAPI 기본 `422` 대신 이 모양으로 응답합니다 |
| `401` | `AUTH_REQUIRED` | 로그인 세션이 없거나 유효하지 않은 경우 |
| `404` | `NOT_FOUND` | `conversation_id`가 없는 방이거나 남의 방인 경우. 두 경우를 구분하지 않아 남의 방이 있는지도 알 수 없습니다 |
| `429` | `TOO_MANY_REQUESTS` | 한 사용자가 1분 안에 10번 넘게 보낸 경우. 방 확인·AI 호출·저장을 하지 않고 바로 거절합니다(운영 기록엔 남음). 거절된 요청은 세지 않아 1분 쉬면 다시 보낼 수 있습니다 |
| `429` | `AI_BUSY` | Gemini 사용 한도를 초과한 경우. 1분 뒤 다시 시도하도록 안내합니다. |
| `500` | `DB_ERROR` | 대화 기록을 조회하거나 저장하는 중 DB 오류가 발생한 경우 |
| `502` | `AI_ERROR` | Gemini 호출이 다른 이유로 실패했거나 답변이 비어 있는 경우 |
| `504` | `AI_TIMEOUT` | Gemini 응답이 30초 제한을 넘겼거나 Gemini가 시간 초과를 반환한 경우 |

`401 AUTH_REQUIRED` 응답 예시

```json
{"error": "AUTH_REQUIRED", "message": "로그인이 필요합니다."}
```

### `GET /api/me/conversations`

현재 사용자의 대화방 목록(사이드바)을 마지막 질문이 최근인 방부터 반환합니다. 방이 없으면 빈 배열(`[]`)입니다.

성공 응답 예시 (`200 OK`)

```json
[
  {"id": 3, "title": "비타민D 섭취 시점은 어떻게 확인하나요?", "updated_at": "2026-12-10T03:10:00Z"},
  {"id": 1, "title": "이전 대화", "updated_at": "2026-12-08T02:00:00Z"}
]
```

### `GET /api/me/chats`

현재 사용자의 질문·답변 기록을 최신순으로 반환합니다. 기록이 없으면 `200 OK`와 빈 배열(`[]`)을 반환합니다. 쿼리 매개변수는 하나만 씁니다.

| 요청 | 반환 |
| --- | --- |
| `GET /api/me/chats` | 내 전체 기록 |
| `GET /api/me/chats?conversation_id=3` | 3번 방의 기록만 |
| `GET /api/me/chats?q=비타민` | 모든 방에서 질문이나 답에 `비타민`이 들어간 기록, 최대 50개. 결과의 `conversation_id`로 그 방을 엽니다 |

검색어의 `%`·`_`는 글자 그대로 찾습니다. SQL `LIKE`에서 두 글자는 "아무 글자"라는 뜻이라, 이스케이프하지 않으면 `%` 하나만 검색해도 모든 기록이 걸립니다.

성공 응답 예시 (`200 OK`)

```json
[
  {
    "conversation_id": 3,
    "question": "비타민D 섭취 시점은 어떻게 확인하나요?",
    "answer": "제품의 섭취 안내를 먼저 확인해 보세요.\n참고용 정보예요. 복용 전에 약사와 상담해 주세요",
    "created_at": "2026-12-07T05:00:00Z"
  }
]
```

`created_at`은 UTC 시각입니다. 응답은 `Z`로 끝나는 형식을 사용하고, 화면에서는 `new Date(created_at).toLocaleString('ko-KR')`로 표시합니다.

| HTTP 상태 | `error` | 발생 조건 |
| --- | --- | --- |
| `400` | `BAD_QUERY` | `conversation_id`와 `q`를 함께 보낸 경우 |
| `401` | `AUTH_REQUIRED` | 로그인 세션이 없거나 유효하지 않은 경우 |
| `404` | `NOT_FOUND` | `conversation_id`가 없는 방이거나 남의 방인 경우 |
| `500` | `DB_ERROR` | DB 조회에 실패한 경우 |

### `GET /health`

서버가 살아 있는지 확인합니다. 로그인 없이 열리고, DB 파일을 실제로 열어 본 뒤 `200 OK`와 `{"status": "ok"}`를 반환합니다. DB를 열지 못하면 `500 DB_ERROR`입니다.

```bash
curl http://<서버 주소>:8000/health
```

### 없는 주소·허용되지 않는 방식

모든 주소에 공통입니다.

| HTTP 상태 | `error` | 발생 조건 |
| --- | --- | --- |
| `404` | `NOT_FOUND` | 없는 주소. 브라우저 주소창으로 연 경우엔 JSON 대신 처음 화면으로 가는 링크가 있는 안내 화면을 보여 줍니다 |
| `405` | `METHOD_NOT_ALLOWED` | 주소는 있지만 허용되지 않는 방식으로 보낸 경우(예: `DELETE /chat`) |

### 모든 응답의 헤더

| 헤더 | 값 | 이유 |
| --- | --- | --- |
| `X-Content-Type-Options` | `nosniff` | 브라우저가 파일 종류를 추측해 스크립트로 실행하지 않게 |
| `X-Frame-Options` | `DENY` | 다른 사이트가 이 화면을 틀 안에 넣어 클릭을 속이지 못하게 |
| `Referrer-Policy` | `same-origin` | 다른 사이트로 넘어갈 때 이 서비스 주소를 넘기지 않게 |
| `Cache-Control` | `no-store` (JSON 응답만) | 대화·방 목록이 브라우저나 중간 서버에 저장되지 않게 |

## DB 구조

SQLite 파일 `chatbot.db` 하나에 저장합니다. 서버를 시작하면 `init_db()`가 저장소 맨 위에 파일과 표를 만듭니다. `*.db`는 커밋하지 않으므로 각자 로컬과 서버에서 따로 생깁니다.

### users — 가입한 사용자

| 칸 | 타입 | 설명 |
| --- | --- | --- |
| `id` | INTEGER, PK | 사용자 번호 |
| `username` | TEXT, UNIQUE | 아이디 (중복 불가) |
| `password_hash` | TEXT | 비밀번호 해시 (원문은 저장하지 않음) |
| `created_at` | TEXT | 가입 시각 |
| `last_login_at` | TEXT | 마지막 로그인 시각 (로그인할 때 기록) |

### conversations — 대화방

| 칸 | 타입 | 설명 |
| --- | --- | --- |
| `id` | INTEGER, PK | 방 번호 |
| `user_id` | INTEGER → `users.id` | 방 주인 |
| `title` | TEXT | 방 제목 (첫 질문 앞 30자) |
| `created_at` | TEXT | 만든 시각 |
| `updated_at` | TEXT | 마지막 대화 시각 (방 목록을 이 순서로 보여 줌) |

### chats — 질문과 답 기록

| 칸 | 타입 | 설명 |
| --- | --- | --- |
| `id` | INTEGER, PK | 대화 번호 (클수록 최신) |
| `user_id` | INTEGER → `users.id` | 누가 물었는지 |
| `conversation_id` | INTEGER → `conversations.id` | 어느 방의 대화인지 |
| `question` | TEXT | 사용자 질문 |
| `answer` | TEXT | 챗봇 답 |
| `created_at` | TEXT | 저장 시각 |

### chat_requests — 운영 기록

| 칸 | 타입 | 설명 |
| --- | --- | --- |
| `id` | INTEGER, PK | 요청 번호 |
| `user_id` | INTEGER → `users.id` | 누가 보냈는지 |
| `conversation_id` | INTEGER → `conversations.id` | 어느 방에서 (없을 수 있음) |
| `status` | TEXT | `ok` 또는 오류 코드 (`AI_TIMEOUT` 등) |
| `latency_ms` | INTEGER | 요청을 받고 응답할 때까지 걸린 시간 |
| `created_at` | TEXT | 요청 시각 |

```mermaid
erDiagram
    users ||--o{ conversations : "가진다"
    users ||--o{ chats : "물었다"
    users ||--o{ chat_requests : "보냈다"
    conversations ||--o{ chats : "담는다"
    conversations ||--o{ chat_requests : "에서"
```

- 질문과 답은 Gemini가 답을 준 뒤 한 줄로 함께 저장됩니다. 입력 오류나 AI 오류로 실패한 질문은 저장되지 않습니다.
- `chat_requests`에는 실패한 요청까지 전부 남지만 질문 내용은 남기지 않습니다. 실패율·응답 시간·요청 수는 상태와 시간만으로 볼 수 있고, 사용자의 글은 `chats` 한 곳에만 둡니다.
- 대화방이 생기기 전의 대화는 서버를 처음 다시 켤 때 사용자마다 "이전 대화" 방 하나로 옮겨집니다. DB 파일에 `PRAGMA user_version = 1`을 적어 두어 다시 켜도 한 번만 옮깁니다.
- DB에 연결할 때마다 세 가지를 켭니다. `foreign_keys`는 없는 사용자·방을 가리키는 줄이 생기지 않게 하고, `journal_mode=WAL`은 쓰는 동안에도 읽기가 막히지 않게 하며, `busy_timeout=5000`은 두 요청이 동시에 저장할 때 바로 실패하지 않고 5초까지 기다리게 합니다.
- `created_at`은 UTC이며 `2026-12-07T05:00:00Z` 형식입니다. 한국 시간보다 9시간 이릅니다. 화면은 `toLocaleString('ko-KR')`로 한국 시간으로 바꿔 보여 줍니다.
- `GET /api/me/chats`는 로그인한 사용자의 `chats`만 `id` 큰 순(최신순)으로 돌려줍니다. `created_at`은 초 단위라 같은 초의 두 질문은 순서를 가를 수 없어 `id`로 정렬합니다.

## DB 확인 가이드

화면을 거치지 않고 대화가 DB에 실제로 저장됐는지 확인합니다. 저장소 맨 위(`chatbot.db`가 있는 곳)에서 실행합니다. 서버에서도 같은 명령을 씁니다.

```bash
python -m sqlite3 chatbot.db < scripts/check_logs.sql
```

Mac·Linux에서 `python`이 없으면 `python3`으로 실행합니다. 별도 설치 없이 파이썬에 들어 있는 sqlite3를 씁니다.

Windows PowerShell은 `<`를 쓸 수 없어 파일 내용을 넘겨 줍니다. Git Bash에서는 한글 주석 때문에 `UnicodeEncodeError`가 나므로 앞에 `PYTHONUTF8=1`을 붙입니다.

```powershell
Get-Content scripts/check_logs.sql -Raw | python -m sqlite3 chatbot.db
```

```bash
PYTHONUTF8=1 python -m sqlite3 chatbot.db < scripts/check_logs.sql
```

`scripts/check_logs.sql`은 다섯 가지를 차례로 보여 줍니다. 결과는 한 줄에 한 행씩 `(1, 7)`처럼 괄호 안에 칸 순서대로 나옵니다.

| # | 보여 주는 것 | 확인할 점 |
| --- | --- | --- |
| 1 | 사용자별 대화 수 (`user_id`, `chat_count`) | 질문한 만큼 수가 늘어나는지 |
| 2 | 사용자별 최근 대화 5개 (`user_id`, `id`, `question`, `answer`, `created_at`) — 사용자 순, 그 안에서 최신순 | 방금 한 질문과 답이 맨 위에 있고, 다른 사용자의 대화와 섞이지 않는지 |
| 3 | 가입한 사용자 (`id`, `username`, `created_at`) | 가입한 아이디가 있는지. 비밀번호 해시는 출력하지 않음 |
| 4 | 주인 없는 기록 (`PRAGMA foreign_key_check`) | 아무것도 나오지 않아야 정상. 나오면 없는 사용자·방을 가리키는 줄이 있음 |
| 5 | 방 하나를 열 때의 조회 방식 (`EXPLAIN QUERY PLAN`) | `SEARCH chats USING INDEX idx_chats_conversation`이 나와야 정상. `SCAN chats`면 표 전체를 훑는 것 |

출력의 `created_at`은 DB 값 그대로라 UTC입니다. 화면의 시간과 9시간 차이가 나는 것이 정상입니다.

### 운영 현황 — `scripts/admin_stats.sql`

관리자 화면 대신 같은 방법으로 실행합니다(파일 이름만 바꿈). 날짜는 한국 날짜로 묶습니다.

| # | 보여 주는 것 |
| --- | --- |
| 1 | 날짜별 요청 수(실패 포함)와 대화로 저장된 수 |
| 2 | 최근 7일 안에 로그인한 사용자 수 |
| 3 | 상태별 요청 수와 비율 — `ok`가 아닌 줄이 실패 |
| 4 | 성공한 요청의 평균·최대 응답 시간(ms) |
| 5 | 요청이 많은 사용자 상위 5명 |
| 6 | 사용자별 대화방 수와 대화 수 |

## 실행 방법

Python 3.12 이상이 필요합니다.

### 로컬

```bash
git clone https://github.com/soy7yos/B7-1_TermProject.git
cd B7-1_TermProject

# Windows
python -m venv .venv
.venv\Scripts\activate
# Mac
python3 -m venv .venv
source .venv/bin/activate

pip install -r requirements.txt
cp .env.example .env          # Windows: copy .env.example .env → 아래 "환경 변수"대로 값 채우기
uvicorn app.main:app --reload
```

http://127.0.0.1:8000 을 열면 로그인 화면이 나옵니다. 가입한 뒤 질문합니다. API는 http://127.0.0.1:8000/docs 에서 직접 호출할 수 있습니다. `chatbot.db`는 첫 실행 때 저장소 맨 위에 생깁니다.

테스트: `python -m unittest discover -s tests` (Mac은 `python3`). `tests/` 안의 `test_*.py`를 전부 찾아 돌리므로 테스트 파일이 늘어도 명령은 같습니다. 진짜 Gemini와 로그인 없이 가짜 AI·테스트 사용자로 돕니다.

### 서버 (AWS EC2, Ubuntu 24.04)

보안 그룹은 SSH 22를 관리자 IP에만, TCP 8000을 전체에 엽니다.

```bash
sudo apt update && sudo apt install -y python3-venv git sqlite3
git clone https://github.com/soy7yos/B7-1_TermProject.git
cd B7-1_TermProject
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
cp .env.example .env && nano .env && chmod 600 .env
sudo cp deploy/chatbot.service /etc/systemd/system/
sudo systemctl daemon-reload && sudo systemctl enable --now chatbot
```

[`deploy/chatbot.service`](deploy/chatbot.service)가 uvicorn을 `--host 0.0.0.0 --port 8000`으로 상시 실행합니다. SSH를 끊거나 서버를 재부팅해도 다시 뜨고, 죽으면 3초 뒤 다시 띄웁니다.

| 할 일 | 명령 |
| --- | --- |
| 새 코드 반영 | `sh deploy/backup.sh && git pull && sudo systemctl restart chatbot` (반영 전에 백업부터) |
| 상태 보기 | `sudo systemctl status chatbot` |
| 로그 보기 | `journalctl -u chatbot -f` |

### 백업과 복구

[`deploy/backup.sh`](deploy/backup.sh)가 `chatbot.db`를 `backups/chatbot_YYYYMMDD.db`로 떠 두고, 14일 지난 백업은 지웁니다. `cp`가 아니라 `sqlite3 .backup`을 쓰는 이유는 WAL 모드에서는 막 저장한 내용이 `chatbot.db-wal`에 따로 있어서, 파일을 그냥 복사하면 그 내용이 빠지거나 깨질 수 있기 때문입니다. `chatbot.db`가 없으면 빈 DB를 백업하지 않고 `backup_fail`을 남기고 멈춥니다. 백업 파일은 `.gitignore`의 `*.db`에 걸려 저장소에 올라가지 않습니다.

하루 1회 자동 실행(한 번만 설정): `crontab -e`를 열고 아래 한 줄을 넣습니다. EC2 서버 시계는 UTC라 `18시`가 한국 시간 새벽 3시입니다.

```
0 18 * * * sh /home/ubuntu/B7-1_TermProject/deploy/backup.sh >> /home/ubuntu/backup.log 2>&1
```

확인: `crontab -l`로 줄이 들어갔는지, 다음 날 `ls backups/`와 `tail ~/backup.log`(`backup_ok file=…`)로 백업이 생겼는지 봅니다.

복구(예: 12월 10일 백업으로 되돌리기):

```bash
cd ~/B7-1_TermProject
sudo systemctl stop chatbot
sqlite3 chatbot.db ".backup chatbot_before_restore.db"   # 되돌리기 전 상태도 남겨 둔다(backup.sh는 같은 날짜 백업을 덮어써서 안 씀)
cp backups/chatbot_20261210.db chatbot.db
rm -f chatbot.db-wal chatbot.db-shm                # 옛 DB에 남은 WAL 조각이 되돌린 DB에 섞이지 않게
sudo systemctl start chatbot
```

## 환경 변수

저장소 맨 위의 `.env`에 둡니다. `app/main.py`가 시작할 때 `load_dotenv()`로 읽습니다. 이름만 [`.env.example`](.env.example)에 있고 값은 각자 채웁니다.

| 이름 | 쓰는 곳 | 값 만드는 법 |
| --- | --- | --- |
| `GEMINI_API_KEY` | `app/ai.py` — Gemini 호출 | Google AI Studio에서 API 키 발급 |
| `SESSION_SECRET_KEY` | `app/auth.py` — 세션 쿠키 서명 | `python -c "import secrets; print(secrets.token_hex(32))"` 결과 |

`GEMINI_API_KEY`가 없으면 질문할 때 `502 AI_ERROR`가 납니다. `SESSION_SECRET_KEY`가 없으면 로그인을 처리하지 못합니다.

## 인증 방식

### 비밀번호 해시

가입할 때 비밀번호 원문은 DB에 저장하지 않습니다. 서버는 비밀번호마다 임의의 16바이트 소금값(salt)을 만들고, PBKDF2-HMAC-SHA256을 600,000회 적용해 해시를 계산합니다. DB의 `password_hash`에는 알고리즘, 반복 횟수, 소금값, 해시 결과가 저장됩니다. 로그인할 때 입력한 비밀번호를 저장된 소금값과 같은 방식으로 계산해 비교합니다.

소금값은 비밀번호마다 달라 같은 비밀번호도 서로 다른 해시가 되게 하며, 비밀번호와 함께 저장해도 되는 값입니다. 반복 계산은 비밀번호를 대량으로 추측하는 데 드는 비용을 높입니다.

### 세션 쿠키

로그인에 성공하면 서버는 사용자 ID에 서명을 붙인 토큰을 `session` 쿠키로 발급합니다. 브라우저는 이후 요청에 쿠키를 보내고, 서버는 서명과 만료 여부를 확인한 뒤 해당 사용자를 식별합니다. 쿠키는 최대 7일 유효하고, 브라우저 스크립트 접근을 막는 `HttpOnly`와 다른 사이트에서의 요청 전송을 제한하는 `SameSite=Lax`가 설정됩니다. HTTPS 연결에서는 `Secure`도 설정되며, 로그아웃하면 쿠키를 삭제합니다.

쿠키 토큰은 서명으로 위조 여부를 확인하지만 암호화되지는 않습니다. 서명 키인 `SESSION_SECRET_KEY`는 `.env`에 안전하게 보관하고 커밋하지 않습니다. 키가 노출되면 세션 토큰을 위조할 수 있고, 키를 바꾸면 기존 쿠키의 서명을 확인할 수 없어 다시 로그인해야 합니다.

## 민감정보 관리

- 키는 코드와 문서에 쓰지 않고 `.env`에서만 읽습니다. `.env`는 `.gitignore`에 있어 커밋되지 않습니다. 저장소에는 이름만 적은 `.env.example`이 있습니다.
- `*.db`도 `.gitignore`에 있습니다. 사용자 아이디와 대화가 들어 있어서입니다.
- 서버의 `.env`는 `chmod 600`으로 서버 계정(`ubuntu`)만 읽을 수 있습니다.
- 대화가 든 DB 파일도 서버 계정만 읽습니다. 서비스 파일의 `UMask=0077`로 서버가 새로 만드는 `chatbot.db`·`-wal`·`-shm`이, `backup.sh`의 `umask 077`로 백업 파일이 `-rw-------`로 생깁니다. 이 설정 전에 만든 파일은 한 번 `chmod 600 chatbot.db* backups/*.db`로 맞춥니다.
- 비밀번호는 원문을 저장하지 않고 `pbkdf2_sha256` 해시만 저장합니다.
- Gemini 무료 등급을 쓰므로 질문에 실제 개인정보를 넣지 않습니다. 가입 화면과 빈 대화방 소개에 대화가 저장되고 Google Gemini로 전송된다는 것, 이름·진단명 같은 개인 건강정보는 적지 말라는 안내를 보여 줍니다.

## 로그

모든 로그는 `시간 수준 모듈 req=요청번호 이벤트 key=value` 한 줄입니다. 질문 내용과 답, 아이디·비밀번호는 로그에 남기지 않습니다.

- **요청 번호**: 요청마다 8자리 번호를 정해 그 요청이 남기는 모든 줄에 `req=`로 붙입니다. 두 사람이 동시에 물어도 `journalctl -u chatbot | grep req=1a2b3c4d`로 한 요청의 줄만 모아 봅니다. 같은 번호를 응답 헤더 `X-Request-ID`로도 돌려주어, 사용자가 오류를 알려 오면 브라우저 개발자 도구의 이 번호로 서버 로그를 찾습니다.
- **시각**: 서버 시계 기준입니다. EC2 서버는 UTC라 한국 시간보다 9시간 이릅니다.
- **보관**: 서버에서는 systemd 저널(`journalctl -u chatbot`)에 쌓입니다. 저널이 정한 용량을 넘으면 오래된 것부터 지워지며, 지금 쓰는 양은 `journalctl --disk-usage`로 봅니다.

| 이벤트 | 남기는 곳 | 뜻 |
| --- | --- | --- |
| `request_received method= path=` | `app/main.py` 미들웨어 | 요청을 받음 |
| `request_invalid method= path= fields=` | `app/main.py` | 형식이 틀린 요청(`400 BAD_REQUEST`). 어느 칸이 틀렸는지만 남기고 보낸 값은 남기지 않음 |
| `http_error status= method= path=` | `app/main.py` | 없는 주소(`404 NOT_FOUND`)나 허용되지 않는 방식(`405 METHOD_NOT_ALLOWED`)으로 온 요청 |
| `db_error method= path=` | `app/main.py` | DB 오류로 `500 DB_ERROR`를 응답함, 원인(traceback) 포함. 조회 실패도 여기 남음 |
| `ai_call_start` | `app/ai.py` | Gemini 호출 시작 |
| `ai_call_success latency_ms=` | `app/ai.py` | 답을 받음, 걸린 시간 |
| `ai_call_failure error= cause= latency_ms=` | `app/ai.py` | `AI_TIMEOUT`·`AI_BUSY`·`AI_ERROR` 중 무엇으로 실패했는지와 실제 예외 이름. `AI_ERROR`면 원인(traceback) 포함 |
| `db_save_success user_id= conversation_id= chat_id=` | `app/db.py` | 질문·답 저장 성공 |
| `db_save_fail user_id=` | `app/db.py` | 저장 실패, 원인(traceback) 포함 |
| `chat_request_save_fail user_id= status=` | `app/db.py` | 운영 기록(`chat_requests`) 저장 실패, 원인 포함. 사용자 응답은 그대로 나감 |
| `chat_done user_id= conversation_id= status= latency_ms=` | `app/chat.py` | 질문 하나가 끝남. 누가 보냈고 어떻게 끝났는지(`ok`·오류 코드), 전체 걸린 시간 |
| `signup_success user_id=` · `signup_fail reason=invalid\|duplicate` | `app/auth.py` | 가입 성공, 가입 실패(아이디·비밀번호 길이 / 이미 있는 아이디) |
| `login_success user_id=` · `login_fail` | `app/auth.py` | 로그인 성공·실패. 실패엔 아이디도 남기지 않음(비밀번호를 아이디 칸에 잘못 넣는 경우가 있어서) |
| `logout` | `app/auth.py` | 로그아웃 |

서버에서 질문 하나를 처리한 로그 (요청 → AI → DB 저장 → 200):

![질문 하나의 서버 로그](docs/logs/server_log_chat.png)

입력 검증(빈 입력·1,000자 초과)에 걸린 질문은 AI를 부르지 않고 400으로 끝납니다:

![입력 검증 400 로그](docs/logs/server_log_400.png)

서버 DB를 [DB 확인 가이드](#db-확인-가이드)의 쿼리로 조회한 결과:

![check_logs.sql 결과 1~2](docs/logs/server_check_logs_1.png)

![check_logs.sql 결과 3~5](docs/logs/server_check_logs_2.png)

## 팀 역할

| 이름 | GitHub | 맡은 부분 |
| --- | --- | --- |
| 강소연 (팀장) | `soy7yos` | 저장소·협업 규칙, 뼈대, DB 저장·조회, 공통 로그, 대화방·검색·운영 기록, 배포·백업, 화면 디자인 |
| 허연진 | `duswls98952` | 채팅 화면, 입력 검증, 내 대화 API·DB 확인 SQL, 로그인 화면 연결, 응답 범위 프롬프트, 사이드바, AI·인증 로그와 저장 안내 |
| 이동현 | `cauchy-P` · `hyunslemma` | Gemini 호출·문맥·타임아웃, 주제 프롬프트, API 명세, 시나리오 테스트 |
| 이열형 | `yhlee53` | 가입·로그인·접근 제어, 인증 테스트, 인증 방식 문서, 마지막 로그인 기록 |

각자 한 일은 아래에 PR 번호와 함께 적습니다. 커밋 수는 저장소 맨 위에서 `git shortlog -sn --no-merges`로 확인합니다.

### 강소연

- 저장소와 협업 규칙: `develop` 브랜치·보호 규칙·이슈, 의존성·`.gitignore`·`.env.example`·PR 템플릿·CONTRIBUTING (#5), 최신 코드 받기 규칙과 `chat.py` 작업 순서 (#8), 커밋 prefix `test` (#26)
- 뼈대: 기능별 라우터 등록, `users`·`chats` 표, `save_chat`·`get_chats` (#7)
- 공통 로그: 요청 수신·DB 저장 성공/실패 로그, DB 오류를 `500 DB_ERROR`로 응답 (#13)
- 배포: EC2 준비, systemd 상시 실행 서비스 파일 (#21), 서버 반영
- JSON 응답에 `charset=utf-8` 명시 (#31)
- README 시스템 구조·실행 방법·환경 변수·민감정보·로그 절 (#32)
- README 팀 역할 절, 리뷰 규칙(승인한 사람이 머지), 대화방 API 약속 (#34)
- 대화방·운영 기록 DB: `conversations`·`chat_requests` 표, 외래 키·WAL·`busy_timeout`, 기존 대화를 "이전 대화" 방으로 한 번만 옮기기, ERD·`admin_stats.sql` (#35)
- 대화방·검색 API: 새 방·방 목록·방별 기록·`LIKE` 검색(`%`·`_` 이스케이프), 남의 방 `404`, 요청마다 운영 기록 (#37)
- 속도 제한 `429 TOO_MANY_REQUESTS`(1분 10번), 보안 헤더·JSON `no-store`, `GET /health` (#40)
- 서버 DB 하루 1회 백업 스크립트(`sqlite3 .backup`)와 복구 방법 (#41)
- 화면 디자인: 채팅·로그인 화면을 약봉투 디자인으로, 다크 모드·모바일 (#51)
- 운영 보강: DB 조회 실패 로그, 형식 오류 `400 BAD_REQUEST` (#52), 요청 번호 `req=`·`X-Request-ID`·`chat_done` 로그 (#55), DB·백업 파일 권한, README 로그·오류 표 갱신 (#58), 서버 로그 캡처 갱신 (#61)
- 릴리스 전 정리: 400·DB 확인 캡처 교체, README 팀 역할·링크 맞추기 (#62)
- 리뷰 승인: #9 #10 #11 #12 #14 #15 #16 #17 #22 #23 #25 #28 #33 #36 #38 #39 #42 #43 #45 #48 #49 #50 #53 #54 #56 #57

### 허연진

- 채팅 화면: 입력창·전송·대화 목록, `GET /` 연결, 답은 `textContent`로만 표시 (#9)
- 입력 검증: 공백만 있으면 `400 EMPTY_INPUT`, 1000자 초과면 `400 TOO_LONG` (#10)
- 내 대화 API: `GET /api/me/chats`, DB 확인용 `check_logs.sql` (#11), 사용자별 최근 대화 조회 (#17)
- 지난 대화 불러오기와 `ko-KR` 시간 표시 (#15)
- 로그인 화면 연결: 로그인 안 하면 `/login`으로 이동, 로그아웃 버튼, 401 처리 (#25)
- README DB 구조·DB 확인 가이드 절 (#22)
- 시나리오 테스트 캡처 `docs/scenario/yj/` (#28)
- 응답 범위 프롬프트: 범위 밖을 의료 판단·무관한 질문으로 나누기, 대화 확인 예시 빼기, 마크다운 기호 막기 (#36)
- 사이드바: 대화방 목록·새 대화·검색, 빈 방 소개와 예시 질문, 429 안내, 다크 모드·좁은 화면 (#38)
- README 팀 역할 줄 (#39)
- 답 끝 고정 문장을 따로 한 줄로: 지시문으로 줄 나누기·직전 질문을 되짚는 답엔 빼기 (#43), 코드로 줄 바꾸기 (#45)
- 지시문을 판단 순서(이어지는 말 → 의료 판단 → 무관 → 일반)로 다시 쓰고 고정 문구를 "참고용 정보예요. 복용 전에 약사와 상담해 주세요"로 바꾸기, README 응답 범위·예시 맞추기 (#50)
- AI 로그를 공통 서식으로 맞추고 실패 원인(`cause=`) 남기기 (#53), 가입 화면·빈 방에 저장·Gemini 전송·개인 건강정보 안내 (#54), 가입·로그인·로그아웃 로그 (#56)
- 시나리오 결과 표 ④ 칸에 고친 PR 번호 적기 (#57), README 팀 역할에 PR 번호와 리뷰 승인 추가 (#59)
- 리뷰 승인: #5 #7 #8 #13 #21 #26 #30 #31 #32 #34 #35 #37 #40 #41 #47 #52 #55 #58 #60 #61

### 이동현

- Gemini 호출: 비동기 호출, 30초 타임아웃, AI 오류 응답과 호출 로그 (#12)
- 대화 문맥: 최근 대화 5쌍을 Gemini에 전달 (#14), 직전 질문을 되짚는 후속 질문 처리 (#30)
- 영양제 주제 프롬프트: 답변 범위와 약사 상담 안내, README 프로젝트 개요와 사용 시나리오 (#16)
- README API 명세: `POST /chat`·`GET /api/me/chats` 요청·응답 예시 (#24), 미로그인 응답 `401 AUTH_REQUIRED` (#29)
- 테스트: 로그인 도입 후 채팅 테스트에 인증 의존성 재정의와 테스트 사용자 추가 (#27)
- 외부 서버 시나리오 테스트: 가입부터 대화방 분리와 검색까지 13단계 검증·캡처 (#42), 결과 표와 새 문구·화면 디자인 반영 재촬영 (#47), 가입 화면 캡처 재촬영 (#60)
- README 팀 역할에 이동현 작업과 PR 번호 (#44)
- 리뷰 승인: #46 #51 #59

### 이열형

- 가입·로그인·접근 제어 및 로그인·회원가입 화면 (#23)
- 인증 동작 테스트: 회원가입, 로그인 성공·실패, 로그아웃 (#33)
- README 인증 방식 절 (#46)
- 로그인 성공 시 마지막 로그인 시각 기록 (#48)
- README 팀 역할에 이열형 역할과 PR 번호 (#49)
- 리뷰 승인: #24 #27 #29 #44
