#!/usr/bin/env bash
set -Eeuo pipefail
cd "$(dirname "$0")/../.."

command -v docker >/dev/null || { echo "docker not found"; exit 10; }
docker compose version >/dev/null
test -f .env || { echo ".env not found"; exit 11; }

docker compose config >/tmp/cigar-compose.config.yml
docker compose build
docker compose up -d postgres
docker compose run --rm backend alembic upgrade head
docker compose run --rm backend alembic current
docker compose run --rm backend alembic history
docker compose up -d
docker compose ps
curl -fsS http://localhost/health/live
curl -fsS http://localhost/health/ready
docker compose restart
curl -fsS --retry 20 --retry-delay 3 http://localhost/health/ready
echo "compose verification completed"
