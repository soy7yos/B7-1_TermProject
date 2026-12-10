#!/bin/sh
# chatbot.db를 backups/에 날짜별로 떠 두고 14일 지난 백업은 지운다 — cron이 하루 1회 실행 (README "백업과 복구")
# cp가 아니라 sqlite3 .backup: WAL 모드라 쓰는 중인 내용이 chatbot.db-wal에 있어 cp로 복사하면 빠지거나 깨질 수 있다
# shortcut: 백업이 같은 서버 디스크에 있어 서버째 잃으면 같이 잃는다, 오래 운영하면 S3 같은 바깥 저장소로 옮긴다
set -eu
umask 077  # 백업 파일에도 대화가 그대로 들어 있다 — 서버 계정만 읽게 만든다
cd "$(dirname "$0")/.."

# 없는 파일에 sqlite3를 돌리면 빈 DB를 새로 만들고 그걸 백업해 버린다 — 그 전에 멈춘다
if [ ! -f chatbot.db ]; then
    echo "backup_fail reason=no_chatbot_db dir=$(pwd)"
    exit 1
fi

mkdir -p backups
out="backups/chatbot_$(date +%Y%m%d).db"
sqlite3 chatbot.db ".backup $out"
find backups -name 'chatbot_*.db' -mtime +14 -delete
echo "backup_ok file=$out"
