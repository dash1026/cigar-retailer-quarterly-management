#!/usr/bin/env bash
set -Eeuo pipefail
cd "$(dirname "$0")/../.."
mkdir -p data/backups
ts=$(date +%Y%m%d_%H%M%S)
: "${POSTGRES_USER:=cigar_app}"
: "${POSTGRES_DB:=cigar_management}"
docker compose exec -T postgres pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" -Fc > "data/backups/db_${ts}.dump"
sha256sum "data/backups/db_${ts}.dump" > "data/backups/db_${ts}.dump.sha256"
echo "created data/backups/db_${ts}.dump"
