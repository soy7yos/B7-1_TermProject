-- 운영 현황을 DB에서 직접 보는 쿼리 (관리자 화면 대신)
-- 실행: python -m sqlite3 chatbot.db < scripts/admin_stats.sql   (Mac은 python3)
-- 날짜는 created_at(UTC)에 9시간을 더해 한국 날짜로 묶는다

-- 1) 날짜별 요청 수 — 실패 포함 전체(chat_requests)와 대화로 남은 수(chats)
SELECT date(created_at, '+9 hours') AS day, COUNT(*) AS requests
FROM chat_requests
GROUP BY day
ORDER BY day DESC;

SELECT date(created_at, '+9 hours') AS day, COUNT(*) AS saved_chats
FROM chats
GROUP BY day
ORDER BY day DESC;

-- 2) 최근 7일 안에 로그인한 사용자 수
SELECT COUNT(*) AS active_users_7d
FROM users
WHERE datetime(last_login_at) >= datetime('now', '-7 days');

-- 3) 상태별 요청 수와 비율 — ok가 아닌 줄이 실패(오류 코드)
SELECT status, COUNT(*) AS n,
       ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM chat_requests), 1) AS pct
FROM chat_requests
GROUP BY status
ORDER BY n DESC;

-- 4) 성공한 요청의 평균·최대 응답 시간(ms)
SELECT ROUND(AVG(latency_ms)) AS avg_ms, MAX(latency_ms) AS max_ms
FROM chat_requests
WHERE status = 'ok';

-- 5) 요청이 많은 사용자 상위 5명 — 남용 확인용
SELECT r.user_id, u.username, COUNT(*) AS requests
FROM chat_requests r JOIN users u ON u.id = r.user_id
GROUP BY r.user_id
ORDER BY requests DESC
LIMIT 5;

-- 6) 사용자별 대화방 수와 대화 수
SELECT u.id AS user_id, u.username,
       (SELECT COUNT(*) FROM conversations c WHERE c.user_id = u.id) AS rooms,
       (SELECT COUNT(*) FROM chats h WHERE h.user_id = u.id) AS chats
FROM users u
ORDER BY u.id;
