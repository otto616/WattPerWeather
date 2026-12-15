#!/usr/bin/env sh
# Start the whole platform from a clean clone:  ./start.sh
# Creates .env from .env.example with random secrets the first time.
set -eu
cd "$(dirname "$0")"

if [ ! -f .env ]; then
  random() { openssl rand -hex 24 2>/dev/null || head -c 24 /dev/urandom | od -An -tx1 | tr -d ' \n'; }
  admin_password="Admin-$(random | cut -c1-12)"
  sed -e "s/^POSTGRES_PASSWORD=.*/POSTGRES_PASSWORD=$(random)/" \
      -e "s/^JWT_SECRET=.*/JWT_SECRET=$(random)$(random)/" \
      -e "s/^INTERNAL_GRPC_TOKEN=.*/INTERNAL_GRPC_TOKEN=$(random)/" \
      -e "s/^ADMIN_PASSWORD=.*/ADMIN_PASSWORD=${admin_password}/" \
      .env.example > .env
  echo "Created .env with random secrets."
  echo "Administrator: admin@wattperweather.cat / ${admin_password}  (also stored in .env)"
fi

docker compose up --build -d
echo
echo "Web:      http://localhost:${WEB_PORT:-8080}"
echo "API docs: http://localhost:${API_PORT:-8000}/docs"
echo "Logs:     docker compose logs -f api ingestion"
