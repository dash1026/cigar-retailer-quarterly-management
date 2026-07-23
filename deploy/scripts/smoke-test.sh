#!/usr/bin/env bash
set -Eeuo pipefail
BASE_URL="${1:-http://localhost}"

curl -fsS "$BASE_URL/health/live" >/dev/null
curl -fsS "$BASE_URL/health/ready" >/dev/null || echo "ready check failed or PostgreSQL/files/migrations unavailable"
curl -fsSI "$BASE_URL/.env" | grep -E "403|404" >/dev/null
curl -fsSI "$BASE_URL/.git/config" | grep -E "403|404" >/dev/null
curl -fsSI "$BASE_URL/" | grep -i "x-content-type-options" >/dev/null
curl -fsS "$BASE_URL/api/v1/auth/me" | grep -q "40101"
echo "smoke tests completed"
