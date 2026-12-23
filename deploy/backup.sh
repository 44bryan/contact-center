#!/usr/bin/env sh
# Database and uploaded files, each night (cron). Run from the project folder. Copy the results off the server.
# NOT YET RUN against a live stack: rehearse a restore before relying on it (docs/DEPLOYMENT.md).
set -eu
umask 077
DEST="${1:-./backups}"
STAMP=$(date -u +%Y%m%dT%H%M%SZ)
compose="docker compose -f docker-compose.prod.yml --env-file .env.production"
mkdir -p "$DEST"
$compose exec -T db pg_dump -U micei -d micei -Fc > "$DEST/db-$STAMP.dump.partial"
mv "$DEST/db-$STAMP.dump.partial" "$DEST/db-$STAMP.dump"
$compose exec -T backend sh -c 'mkdir -p /app/data/uploads && tar -C /app/data -czf - uploads' > "$DEST/files-$STAMP.tar.gz.partial"
mv "$DEST/files-$STAMP.tar.gz.partial" "$DEST/files-$STAMP.tar.gz"
find "$DEST" -type f \( -name 'db-*.dump' -o -name 'files-*.tar.gz' \) -mtime +"${KEEP_DAYS:-14}" -delete
echo "Saved $DEST/db-$STAMP.dump and $DEST/files-$STAMP.tar.gz"
