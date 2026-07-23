#!/usr/bin/env bash
set -Eeuo pipefail
TAG=${1:?usage: deploy.sh <git-tag>}
cd /opt/cigar-retailer-quarterly-management
git fetch --tags
bash deploy/scripts/backup-db.sh
git checkout "$TAG"
docker compose build
docker compose run --rm backend alembic upgrade head
docker compose up -d
docker compose ps
curl -fsS http://localhost/health/ready
