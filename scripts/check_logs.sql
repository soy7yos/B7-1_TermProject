-- 대화 기록을 DB에서 직접 확인하는 쿼리
-- 실행: python -m sqlite3 chatbot.db < scripts/check_logs.sql   (Mac은 python3)
-- created_at은 DB 값 그대로 — UTC라 한국 시간보다 9시간 이르다

-- 1) 사용자별 대화 수
SELECT user_id, COUNT(*) AS chat_count
FROM chats
GROUP BY user_id;

-- 2) 사용자별 최근 대화 5개 (사용자 순, 그 안에서 최신순)
-- ROW_NUMBER()로 사용자마다 최신 대화부터 1, 2, 3… 번호를 매기고 5번까지만 남긴다
SELECT user_id, id, question, answer, created_at
FROM (
    SELECT *, ROW_NUMBER() OVER (PARTITION BY user_id ORDER BY id DESC) AS rn
    FROM chats
)
WHERE rn <= 5
ORDER BY user_id, id DESC;

-- 3) 가입한 사용자 (비밀번호 해시는 보지 않는다)
SELECT id, username, created_at
FROM users;

-- 4) 주인 없는 기록 — 없는 사용자·방을 가리키는 줄. 아무것도 안 나오면 정상
PRAGMA foreign_key_check;

-- 5) 방 하나를 열 때 인덱스를 쓰는지 — SEARCH ... USING INDEX idx_chats_conversation이 나오면 정상(SCAN chats면 표 전체를 훑는 것)
EXPLAIN QUERY PLAN
SELECT question, answer, created_at FROM chats WHERE conversation_id = 1 ORDER BY id DESC;
