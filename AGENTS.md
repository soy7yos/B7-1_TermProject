# 규칙
이 repo는 4명이 나눠 만드는 FastAPI 챗봇이다. 코드를 쓰기 전에 CONTRIBUTING.md의 "API 약속"을 읽는다.
- 내 이슈에 적힌 파일만 고친다. 다른 사람 파일은 읽기만 한다
- 함수 이름·인자·반환 모양(API 약속)은 바꾸지 않는다. 바꿔야 하면 코드 대신 그 이유를 알려 준다
- Gemini 호출은 `async def` + `await`(`client.aio`). 동기 호출 금지 — 서버 전체가 멈춘다
- 화면에 사용자 입력·챗봇 답을 넣을 땐 `textContent`만. `innerHTML` 금지(XSS)
- SQL은 `?` 자리표시자만. 문자열 이어 붙이기 금지(SQL 인젝션)
- 키·비밀번호는 코드에 쓰지 않는다. `.env`에서 읽는다
- 라이브러리를 추가하면 `requirements.txt`도 같이 고친다
