#!/usr/bin/env bash
set -Eeuo pipefail
cd "$(dirname "$0")/../.."
mkdir -p data/backups
ts=$(date +%Y%m%d_%H%M%S)
tar -czf "data/backups/files_${ts}.tar.gz" data/uploads data/exports .env
sha256sum "data/backups/files_${ts}.tar.gz" > "data/backups/files_${ts}.tar.gz.sha256"
