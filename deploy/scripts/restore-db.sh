#!/usr/bin/env bash
set -Eeuo pipefail
if [ $# -ne 1 ]; then echo "usage: $0 data/backups/db_YYYYmmdd_HHMMSS.dump"; exit 2; fi
cd "$(dirname "$0")/../.."
sha256sum -c "$1.sha256"
read -r -p "Restore $1 to ${POSTGRES_DB:-cigar_management}? type RESTORE: " ans
[ "$ans" = "RESTORE" ] || exit 1
bash deploy/scripts/backup-db.sh
: "${POSTGRES_USER:=cigar_app}"
: "${POSTGRES_DB:=cigar_management}"
docker compose exec -T postgres pg_restore -U "$POSTGRES_USER" -d "$POSTGRES_DB" --clean --if-exists < "$1"
