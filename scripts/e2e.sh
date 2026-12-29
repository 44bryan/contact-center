#!/usr/bin/env bash
# Isolated end-to-end run: a brand-new test database, the API, the background worker, the web app, then the browser checks one after another.
#
#   scripts/e2e.sh                     run every check
#   scripts/e2e.sh e2e/bi.mjs ...      run only these (paths relative to frontend/)
#
# The exit code is 0 only when EVERY check exited 0. Nothing is filtered: each check's own exit code is what counts.
# Never touches the development or any real database. Stops only the processes it started.
set -u
if pwd -W >/dev/null 2>&1; then ROOT="$(cd "$(dirname "$0")/.." && pwd -W)"; else ROOT="$(cd "$(dirname "$0")/.." && pwd)"; fi  # a Windows path when on Windows, for Python
WORK="${E2E_WORK:-$ROOT/backend/data/e2e-run}"
API_PORT="${E2E_API_PORT:-8010}"; WEB_PORT="${E2E_WEB_PORT:-5291}"
if [ -x "$ROOT/backend/.venv/Scripts/python.exe" ]; then PY="$ROOT/backend/.venv/Scripts/python.exe"; else PY="$ROOT/backend/.venv/bin/python"; fi
listeners() { if command -v netstat >/dev/null 2>&1; then netstat -ano 2>/dev/null | awk -v p=":$1\$" '$2 ~ p && $4 == "LISTENING" {print $5}' | sort -u; fi; }
for port in "$API_PORT" "$WEB_PORT"; do [ -n "$(listeners "$port")" ] && { echo "port $port is in use; not starting"; exit 2; }; done

ALL=(e2e/login.mjs e2e/seed.mjs e2e/flows.mjs e2e/live.mjs e2e/roles.mjs e2e/widths.mjs e2e/french.mjs e2e/quality.mjs e2e/workspace.mjs
     e2e/routing.mjs e2e/waiting.mjs e2e/attendance.mjs e2e/outbound.mjs e2e/email.mjs e2e/ai.mjs e2e/themes.mjs e2e/wall.mjs
     e2e/tasks.mjs e2e/studio.mjs e2e/workflows.mjs e2e/workforce.mjs e2e/governance.mjs e2e/accounts.mjs e2e/media.mjs e2e/bi.mjs
     e2e/quick.mjs e2e/summary.mjs e2e/setup.mjs e2e/sweep.mjs)
if [ "$#" -gt 0 ]; then CHECKS=(e2e/login.mjs e2e/seed.mjs "$@"); else CHECKS=("${ALL[@]}"); fi

rm -rf "$WORK"; mkdir -p "$WORK/uploads" "$WORK/backups" "$WORK/logs"
export DATABASE_URL="sqlite:///$WORK/test.db" UPLOAD_DIR="$WORK/uploads" BACKUP_DIR="$WORK/backups" RUN_SCHEDULER=false
export BACKUP_KEY="$("$PY" -c 'from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())')"
export E2E_URL="http://127.0.0.1:$WEB_PORT" E2E_ADMIN_EMAIL="admin@micei.local" E2E_ADMIN_PASSWORD="ChangeMe-Demo-2026" E2E_TEST_PASSWORD="E2e-Pass-$RANDOM-$RANDOM-Xz" E2E_PYTHON="$PY"
export WORKER_INTERVAL_SECONDS=3 MSYS_NO_PATHCONV=1
# The checks sign in once and reuse that token for the whole run (up to an hour). Production tokens last 15 minutes and renew through a cookie the checks do not keep, so the TEST server allows longer ones. Raised request limit: one scripted person makes far more requests than a real one.
export JWT_TTL_MINUTES=240 API_RATE_LIMIT_PER_MINUTE="${API_RATE_LIMIT_PER_MINUTE:-6000}"

MARK="e2e-worker-$$-$RANDOM"
# Stops only what this script started: whatever listens on its two ports, and the worker, which carries a unique marker on its command line.
stop() {
  for port in "$API_PORT" "$WEB_PORT"; do for pid in $(listeners "$port"); do taskkill /F /T /PID "$pid" >/dev/null 2>&1 || kill "$pid" >/dev/null 2>&1; done; done
  if command -v powershell >/dev/null 2>&1; then
    powershell -NoProfile -Command "Get-CimInstance Win32_Process | Where-Object { \$_.CommandLine -like '*$MARK*' } | ForEach-Object { taskkill /F /T /PID \$_.ProcessId | Out-Null }" >/dev/null 2>&1
  else pkill -f "$MARK" >/dev/null 2>&1; fi
}
trap stop EXIT

export PUBLIC_BASE_URL="${PUBLIC_BASE_URL:-http://127.0.0.1:$API_PORT}"
(cd "$ROOT/backend" && "$PY" -m alembic upgrade head > "$WORK/logs/migrate.log" 2>&1) || { echo "migration failed:"; tail -5 "$WORK/logs/migrate.log"; exit 2; }
(cd "$ROOT/backend" && exec "$PY" -m uvicorn app.main:app --port "$API_PORT" > "$WORK/logs/api.log" 2>&1) &
(cd "$ROOT/backend" && exec "$PY" -c "import runpy; runpy.run_module('app.worker', run_name='__main__')  # $MARK" > "$WORK/logs/worker.log" 2>&1) &
(cd "$ROOT/frontend" && VITE_API_PROXY="http://127.0.0.1:$API_PORT" exec node node_modules/vite/bin/vite.js --host 127.0.0.1 --port "$WEB_PORT" --strictPort > "$WORK/logs/vite.log" 2>&1) &
for _ in $(seq 1 60); do curl -sf "http://127.0.0.1:$WEB_PORT/api/v1/health/live" >/dev/null 2>&1 && break; sleep 1; done
curl -sf "http://127.0.0.1:$WEB_PORT/api/v1/health/live" >/dev/null 2>&1 || { echo "the test servers did not start"; tail -5 "$WORK/logs/api.log"; exit 2; }
grep -q "automation worker started" "$WORK/logs/worker.log" 2>/dev/null || sleep 3
grep -q "automation worker started" "$WORK/logs/worker.log" || { echo "the background worker did not start"; exit 2; }

cd "$ROOT/frontend" || exit 2
FAILED=(); PASSED=0
for check in "${CHECKS[@]}"; do
  log="$WORK/logs/$(basename "$check").log"
  timeout "${E2E_TIMEOUT:-900}" node "$check" > "$log" 2>&1; code=$?
  if [ "$code" -eq 0 ]; then PASSED=$((PASSED+1)); echo "PASS  $check"; else FAILED+=("$check"); echo "FAIL  $check (exit $code), see $log"; tail -4 "$log" | cut -c1-200; fi
done
echo "---"; echo "$PASSED passed, ${#FAILED[@]} failed"
[ "${#FAILED[@]}" -eq 0 ]
