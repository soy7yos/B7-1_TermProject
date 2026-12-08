-- 대화 기록을 DB에서 직접 확인하는 쿼리
-- 실행: python -m sqlite3 chatbot.db < scripts/check_logs.sql   (Mac은 python3)
-- created_at은 DB 값 그대로 — UTC라 한국 시간보다 9시간 이르다

-- 1) 사용자별 대화 수
SELECT user_id, COUNT(*) AS chat_count
FROM chats
GROUP BY user_id;

-- 2) 최근 대화 10개 (최신순)
SELECT id, user_id, question, answer, created_at
FROM chats
ORDER BY id DESC
LIMIT 10;

-- 3) 가입한 사용자 (비밀번호 해시는 보지 않는다)
SELECT id, username, created_at
FROM users;
