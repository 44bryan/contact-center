#!/usr/bin/env sh
# Run every few minutes from cron or a monitoring tool. Exit 1 and say why when something needs attention.
set -u
URL="${1:?usage: check.sh https://host [backup folder]}"
BACKUPS="${2:-./backups}"
bad=0
curl -fsS --max-time 10 "$URL/api/v1/health/ready" > /dev/null || { echo "The application is not answering"; bad=1; }
[ -n "$(find "$BACKUPS" -name 'db-*.dump' -mtime -2 2>/dev/null | head -1)" ] || { echo "No database backup in the last two days"; bad=1; }
used=$(df -P . | awk 'NR==2 {sub("%","",$5); print $5}')
[ "$used" -lt 85 ] || { echo "The disk is ${used}% full"; bad=1; }
exit $bad
