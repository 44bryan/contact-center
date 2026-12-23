#!/usr/bin/env bash
# usage: bash scripts/loadext.sh <label> [phones]
# Extended synthetic load scenarios on an isolated API (port 8020), its own fresh database (a new folder per run) and its own worker.
# Simulated only: signed fake webhook payloads, mock AI, no real send. Stops only the processes it started.
ROOT="$(cd "$(dirname "$0")/.." && pwd -W)"; LABEL="$1"; P="${2:-50}"
listeners() { netstat -ano | awk -v p=":$1\$" '$2 ~ p && $4 == "LISTENING" {print $5}' | sort -u; }
[ -n "$(listeners 8020)" ] && { echo "port 8020 is in use"; exit 1; }
W="$ROOT/backend/data/loadext-$LABEL-$(date +%H%M%S)"; mkdir -p "$W"
export DATABASE_URL="${LOAD_DATABASE_URL:-sqlite:///$W/load.db}" UPLOAD_DIR="$W/uploads" BACKUP_DIR="$W/backups" RUN_SCHEDULER=false WORKER_INTERVAL_SECONDS=3
export WHATSAPP_APP_SECRET="load-test-secret" API_RATE_LIMIT_PER_MINUTE=0
cd "$ROOT/backend"
.venv/Scripts/python -m alembic upgrade head > "$W/migrate.log" 2>&1 || { echo "migration failed"; exit 1; }
.venv/Scripts/python -m uvicorn app.main:app --port 8020 > "$W/api.log" 2>&1 &
for _ in $(seq 1 40); do curl -sf http://127.0.0.1:8020/api/v1/health/live >/dev/null 2>&1 && break; sleep 1; done
.venv/Scripts/python -c "import sys; sys.path.insert(0,'.'); from app.worker import main; main()" > "$W/worker.log" 2>&1 &
WPID=$!
.venv/Scripts/python tools/load_extended.py --label "$LABEL" --phones "$P" --secret load-test-secret
for pid in $(listeners 8020); do MSYS_NO_PATHCONV=1 taskkill /F /T /PID "$pid" >/dev/null 2>&1; done
MSYS_NO_PATHCONV=1 taskkill /F /T /PID "$WPID" >/dev/null 2>&1
powershell -NoProfile -Command "Get-CimInstance Win32_Process | Where-Object { \$_.CommandLine -like '*loadext*' -or (\$_.CommandLine -like '*app.worker*' -and \$_.CommandLine -like '*micei-contact-centre 2*') } | ForEach-Object { Stop-Process -Id \$_.ProcessId -Force }" >/dev/null 2>&1
echo "server errors (500) in api log: $(grep -c ' 500 ' "$W/api.log")  | database is locked: $(grep -ci 'database is locked' "$W/api.log")  | tracebacks: $(grep -c Traceback "$W/api.log")"
echo "left listening on 8020: $(listeners 8020)"
