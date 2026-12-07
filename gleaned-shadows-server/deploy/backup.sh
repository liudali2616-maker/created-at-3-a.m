#!/usr/bin/env bash
# 用法：在仓库根目录执行
#   bash gleaned-shadows-server/deploy/backup.sh
# 环境变量：
#   BACKUP_DIR 备份目录（默认 gleaned-shadows-server/deploy/backups）
#   KEEP       保留份数（默认 7）
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
COMPOSE_FILE="$ROOT_DIR/gleaned-shadows-server/deploy/docker-compose.prod.yml"
BACKUP_DIR="${BACKUP_DIR:-$ROOT_DIR/gleaned-shadows-server/deploy/backups}"
KEEP="${KEEP:-7}"

mkdir -p "$BACKUP_DIR"
STAMP="$(date +%Y%m%d-%H%M%S)"
TARGET="$BACKUP_DIR/gleaned_shadows-$STAMP.sql.gz"

docker compose -f "$COMPOSE_FILE" exec -T mysql \
  sh -c 'exec mysqldump -uroot -p"$MYSQL_ROOT_PASSWORD" --single-transaction --routines --triggers gleaned_shadows' \
  | gzip > "$TARGET"

echo "backup written: $TARGET"

ls -1t "$BACKUP_DIR"/gleaned_shadows-*.sql.gz | tail -n +"$((KEEP + 1))" | xargs -r rm --
echo "kept latest $KEEP backups"
