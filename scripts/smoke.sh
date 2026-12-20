#!/usr/bin/env sh
# Smoke test of a running stack: the web, the API through nginx, auth, roles, analytics and
# the admin endpoints. It never starts an ETL, so it does not call the public APIs.
#
#   scripts/smoke.sh                       # http://localhost:${WEB_PORT:-8080}
#   scripts/smoke.sh http://localhost:8081
#
# The admin checks use ADMIN_EMAIL / ADMIN_PASSWORD from the environment or from .env.
set -eu

cd "$(dirname "$0")/.."
env_value() { [ -f .env ] && grep -E "^$1=" .env | tail -1 | cut -d= -f2- || true; }

BASE="${1:-http://localhost:$(env_value WEB_PORT | grep . || echo 8080)}"
API="$BASE/api"
ADMIN_EMAIL="${ADMIN_EMAIL:-$(env_value ADMIN_EMAIL)}"
ADMIN_PASSWORD="${ADMIN_PASSWORD:-$(env_value ADMIN_PASSWORD)}"
TMP="$(mktemp)"
trap 'rm -f "$TMP"' EXIT
FAILED=0

# check <expected status> <label> <curl args...>; the body is left in $TMP
check() {
  expected="$1"; label="$2"; shift 2
  status="$(curl -s -o "$TMP" -w '%{http_code}' --max-time 15 "$@" || echo 000)"
  if [ "$status" = "$expected" ]; then
    printf '  ok    %-48s %s\n' "$label" "$status"
  else
    printf '  FAIL  %-48s got %s, expected %s\n' "$label" "$status" "$expected"
    FAILED=$((FAILED + 1))
  fi
}
json() { python3 -c "import json,sys; d=json.load(open('$TMP')); print($1)"; }
login() {
  check 200 "login $1" -X POST "$API/auth/login" -H 'Content-Type: application/json' \
    -d "{\"email\":\"$1\",\"password\":\"$2\"}" >&2   # status line to the terminal, token to the caller
  json "d.get('access_token','')"
}

echo "Smoke test against $BASE"

echo "Platform"
check 200 "web page" "$BASE/"
check 200 "GET /health" "$API/health"
echo "        health: $(json "d['status']"), database $(json "d['database']['status']"), ingestion $(json "d['ingestion_service']['status']")"
check 200 "Swagger UI (served offline)" "$API/docs"

echo "Auth"
EMAIL="smoke-$(date +%s)@example.com"
check 201 "register a user" -X POST "$API/auth/register" -H 'Content-Type: application/json' \
  -d "{\"email\":\"$EMAIL\",\"password\":\"Smoke12345\",\"full_name\":\"Smoke test\"}"
check 409 "register the same e-mail again" -X POST "$API/auth/register" -H 'Content-Type: application/json' \
  -d "{\"email\":\"$EMAIL\",\"password\":\"Smoke12345\",\"full_name\":\"Smoke test\"}"
check 401 "wrong password" -X POST "$API/auth/login" -H 'Content-Type: application/json' \
  -d "{\"email\":\"$EMAIL\",\"password\":\"Wrong12345\"}"
USER_TOKEN="$(login "$EMAIL" Smoke12345)"
[ -n "$USER_TOKEN" ] || FAILED=$((FAILED + 1))
check 401 "no token" "$API/counties"

echo "User"
AUTH="Authorization: Bearer $USER_TOKEN"
check 200 "GET /counties" -H "$AUTH" "$API/counties"
echo "        counties: $(json "len(d['items'])")"
check 200 "GET /analytics/summary" -H "$AUTH" "$API/analytics/summary"
check 200 "GET /analytics/opportunity-ranking" -H "$AUTH" "$API/analytics/opportunity-ranking?technology=all"
check 400 "inverted period is refused" -H "$AUTH" "$API/analytics/opportunity-ranking?date_from=2025-05-01&date_to=2025-01-01"
check 403 "a user cannot list users" -H "$AUTH" "$API/users"
check 403 "a user cannot start an ETL" -X POST -H "$AUTH" "$API/etl/icaen/run"

if [ -n "$ADMIN_EMAIL" ] && [ -n "$ADMIN_PASSWORD" ]; then
  echo "Admin"
  ADMIN_TOKEN="$(login "$ADMIN_EMAIL" "$ADMIN_PASSWORD")"
  [ -n "$ADMIN_TOKEN" ] || FAILED=$((FAILED + 1))
  AUTH="Authorization: Bearer $ADMIN_TOKEN"
  check 200 "GET /users" -H "$AUTH" "$API/users?role=user"
  check 200 "GET /etl/icaen/history" -H "$AUTH" "$API/etl/icaen/history"
  check 200 "GET /admin/usage" -H "$AUTH" "$API/admin/usage"
  check 200 "GET /admin/raw/weather_daily" -H "$AUTH" "$API/admin/raw/weather_daily?limit=5"
else
  echo "Admin checks skipped (set ADMIN_EMAIL and ADMIN_PASSWORD)"
fi

if [ "$FAILED" -gt 0 ]; then
  echo "Smoke test FAILED: $FAILED check(s)"
  exit 1
fi
echo "Smoke test passed"
