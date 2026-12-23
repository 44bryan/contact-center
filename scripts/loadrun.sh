#!/usr/bin/env bash
# usage: bash scripts/loadrun.sh <label> <conversations> [msgs]
# A TEST API (port 8020) with a fresh database and its OWN separate worker, then the synthetic load test. Everything is simulated: the mock AI
# provider, simulated WhatsApp. Stops only the processes it started. Run one at a time (this computer has little memory).
ROOT="$(cd "$(dirname "$0")/.." && pwd -W)"; LABEL="$1"; N="${2:-50}"; M="${3:-4}"
W="$ROOT/backend/data/load-run"; MARK="micei-load-worker-$$"
listeners() { netstat -ano | awk -v p=":$1\$" '$2 ~ p && $4 == "LISTENING" {print $5}' | sort -u; }
[ -n "$(listeners 8020)" ] && { echo "port 8020 is in use"; exit 1; }
rm -rf "$W"; mkdir -p "$W"
export API_RATE_LIMIT_PER_MINUTE=0 DATABASE_URL="${LOAD_DATABASE_URL:-sqlite:///$W/load.db}" UPLOAD_DIR="$W/uploads" BACKUP_DIR="$W/backups" RUN_SCHEDULER=false WORKER_INTERVAL_SECONDS=3
cd "$ROOT/backend"
.venv/Scripts/python -m alembic upgrade head > "$W/migrate.log" 2>&1 || { echo "migration failed"; exit 1; }
.venv/Scripts/python -m uvicorn app.main:app --port 8020 > "$W/api.log" 2>&1 &
for _ in $(seq 1 40); do curl -sf http://127.0.0.1:8020/api/v1/health/live >/dev/null 2>&1 && break; sleep 1; done
PID="$(listeners 8020 | head -1)"
.venv/Scripts/python -c "import sys,time; sys.argv=['$MARK']; sys.path.insert(0,'.'); from app.worker import main; main()" > "$W/worker.log" 2>&1 &
WPID=$!
.venv/Scripts/python tools/load_test.py --pid "$PID" --label "$LABEL" --convs "$N" --msgs "$M"
for pid in $(listeners 8020); do MSYS_NO_PATHCONV=1 taskkill /F /T /PID "$pid" >/dev/null 2>&1; done
MSYS_NO_PATHCONV=1 taskkill /F /T /PID "$WPID" >/dev/null 2>&1
powershell -NoProfile -Command "Get-CimInstance Win32_Process | Where-Object { \$_.CommandLine -like '*app.worker*' -and \$_.CommandLine -like '*micei-contact-centre 2*' } | ForEach-Object { Stop-Process -Id \$_.ProcessId -Force }" >/dev/null 2>&1
sleep 2
echo "database is locked in api log: $(grep -ci 'database is locked' "$W/api.log")  | worker heartbeats ok: $(grep -c . "$W/worker.log")"
echo "left listening on 8020: $(listeners 8020)"
