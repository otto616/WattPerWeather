# One image for the two Python services (they share the data model):
#   api        -> uvicorn wpw.api.main:create_app
#   ingestion  -> python -m wpw.ingestion
# Build context: repository root (needs proto/ and backend/).
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

COPY backend/requirements.txt .
RUN pip install -r requirements.txt

# gRPC stubs are generated from the versioned contract at build time.
COPY proto /proto
RUN python -m grpc_tools.protoc -I /proto --python_out=/app --pyi_out=/app --grpc_python_out=/app \
        /proto/wpw_proto/ingestion/v1/ingestion.proto

COPY backend/wpw /app/wpw

RUN useradd --system --uid 10001 app && chown -R app /app
USER app

EXPOSE 8000 50051
CMD ["sh", "-c", "uvicorn --factory wpw.api.main:create_app --host 0.0.0.0 --port 8000 --workers ${API_WORKERS:-2} --no-access-log --proxy-headers --forwarded-allow-ips 172.16.0.0/12,10.0.0.0/8,192.168.0.0/16"]
