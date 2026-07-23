#!/usr/bin/env bash
set -Eeuo pipefail
find data/temp -type f -mtime +2 -delete
find data/backups -type f -mtime +35 -delete
