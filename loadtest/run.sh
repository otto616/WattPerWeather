#!/bin/sh
# Runs the load test at two levels (10 and 50 users, 60 s each) and writes CSV results.
#   docker compose --profile loadtest run --rm -e LABEL=baseline locust
#   docker compose --profile loadtest run --rm -e LABEL=grpc -e LOCUST_SCENARIO=grpc_hop locust
set -eu
cd /mnt/loadtest
LABEL="${LABEL:-run}"
DURATION="${DURATION:-60s}"
mkdir -p results
for USERS in ${LEVELS:-10 50}; do
  echo "== ${LABEL}: ${USERS} users for ${DURATION}"
  locust -f locustfile.py --headless --only-summary -u "$USERS" -r "$USERS" -t "$DURATION" \
    --host "${TARGET_HOST:-http://api:8000}" --csv "results/${LABEL}_u${USERS}" || true
done
python3 summarize.py results
