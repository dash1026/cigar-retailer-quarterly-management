#!/usr/bin/env bash
set -Eeuo pipefail
TAG=${1:?usage: rollback.sh <git-tag>}
cd /opt/cigar-retailer-quarterly-management
git checkout "$TAG"
docker compose build
docker compose up -d
curl -fsS http://localhost/health/live
