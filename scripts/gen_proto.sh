#!/usr/bin/env sh
# Generate the Python gRPC stubs from proto/ into backend/ (git-ignored).
# Used by the Dockerfile and for local development / tests.
set -eu
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PYTHON="${PYTHON:-python}"
"$PYTHON" -m grpc_tools.protoc \
  -I "$ROOT/proto" \
  --python_out="$ROOT/backend" \
  --pyi_out="$ROOT/backend" \
  --grpc_python_out="$ROOT/backend" \
  "$ROOT/proto/wpw_proto/ingestion/v1/ingestion.proto"
echo "gRPC stubs generated in backend/wpw_proto/"
