#!/usr/bin/env bash
# Executa les dues càrregues (10 i 50 usuaris, 60 s cadascuna). Ús: loadtests/run.sh <etiqueta> [host]
set -euo pipefail
LABEL="${1:?etiqueta, per exemple before o after}"; HOST="${2:-http://localhost:8000}"
cd "$(dirname "$0")/.."
for USERS in 10 50; do
  .venv/bin/locust -f loadtests/locustfile.py --headless -u "$USERS" -r "$USERS" -t 60s \
    --host "$HOST" --csv "loadtests/results/${LABEL}-${USERS}users" --only-summary
done
