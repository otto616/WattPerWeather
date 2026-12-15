"""Client of the internal ingestion service (Module E).

Every call sets a deadline and sends the shared secret and the request id as
metadata. gRPC status codes are translated to HTTP in ONE place
(``GRPC_TO_HTTP``), documented in docs/api.md:

=====================  ====  ==============================================
gRPC status            HTTP  Meaning for the client
=====================  ====  ==============================================
INVALID_ARGUMENT       400   bad source / key
NOT_FOUND              404   run or source not found
FAILED_PRECONDITION    409   a run of that source is already in progress
ALREADY_EXISTS         409   conflict
UNAUTHENTICATED        502   API and ingestion secrets do not match (our bug)
PERMISSION_DENIED      502   idem
RESOURCE_EXHAUSTED     429   ingestion service overloaded
UNAVAILABLE            503   ingestion service down or unreachable
DEADLINE_EXCEEDED      504   ingestion service too slow
anything else          502   unexpected error in the ingestion service
=====================  ====  ==============================================
"""

from __future__ import annotations

import logging
import threading
import uuid
from collections.abc import Iterator

import grpc

from wpw.api.errors import ApiError
from wpw.core.config import Settings
from wpw.core.logging import request_id_var
from wpw_proto.ingestion.v1 import ingestion_pb2 as pb
from wpw_proto.ingestion.v1 import ingestion_pb2_grpc as pb_grpc

logger = logging.getLogger(__name__)

GRPC_TO_HTTP = {
    grpc.StatusCode.INVALID_ARGUMENT: 400,
    grpc.StatusCode.NOT_FOUND: 404,
    grpc.StatusCode.FAILED_PRECONDITION: 409,
    grpc.StatusCode.ALREADY_EXISTS: 409,
    grpc.StatusCode.UNAUTHENTICATED: 502,
    grpc.StatusCode.PERMISSION_DENIED: 502,
    grpc.StatusCode.RESOURCE_EXHAUSTED: 429,
    grpc.StatusCode.UNAVAILABLE: 503,
    grpc.StatusCode.DEADLINE_EXCEEDED: 504,
}


def grpc_error_to_api(exc: grpc.RpcError) -> ApiError:
    code = exc.code() if hasattr(exc, "code") else grpc.StatusCode.UNKNOWN
    status = GRPC_TO_HTTP.get(code, 502)
    detail = exc.details() if hasattr(exc, "details") else str(exc)
    if status == 503:
        message = "Ingestion service unavailable; stored data is still served"
    elif status == 504:
        message = "Ingestion service did not answer in time"
    elif status == 502:
        message = "Ingestion service error"
    else:
        message = detail or code.name
    return ApiError(status, message, details=[{"grpc_status": code.name, "grpc_detail": detail}])


def run_to_dict(run: pb.Run) -> dict:
    return {"run_id": run.run_id, "source": run.source, "status": run.status, "fetched": run.fetched,
            "stored": run.stored, "error": run.error or None, "started_at": run.started_at or None,
            "finished_at": run.finished_at or None, "trigger": run.trigger, "reused": run.reused}


class IngestionClient:
    def __init__(self, settings: Settings):
        self._settings = settings
        self._channel: grpc.Channel | None = None
        self._stub: pb_grpc.IngestionStub | None = None
        self._lock = threading.Lock()

    @property
    def stub(self) -> pb_grpc.IngestionStub:
        with self._lock:
            if self._stub is None:
                # Reconnect quickly after the ingestion service restarts (gRPC's default
                # backoff grows to 120 s, which keeps /health "unavailable" for minutes).
                self._channel = grpc.insecure_channel(self._settings.ingestion_grpc_target, options=[
                    ("grpc.initial_reconnect_backoff_ms", 500),
                    ("grpc.min_reconnect_backoff_ms", 500),
                    ("grpc.max_reconnect_backoff_ms", 5000),
                    ("grpc.keepalive_time_ms", 30000),
                ])
                self._stub = pb_grpc.IngestionStub(self._channel)
            return self._stub

    def _reset(self) -> None:
        """Drop the channel after UNAVAILABLE: when the ingestion container restarts
        it may get a new IP, and a fresh channel resolves the name again."""
        with self._lock:
            if self._channel is not None:
                self._channel.close()
            self._channel, self._stub = None, None

    def _metadata(self) -> tuple:
        return (("x-internal-token", self._settings.internal_grpc_token),
                ("x-request-id", request_id_var.get()))

    def _call(self, method: str, request, timeout: float | None = None):
        try:
            return getattr(self.stub, method)(request, timeout=timeout or self._settings.grpc_deadline_seconds,
                                              metadata=self._metadata())
        except grpc.RpcError as exc:
            logger.warning("grpc call failed", extra={"method": method, "grpc_status": exc.code().name})
            if exc.code() == grpc.StatusCode.UNAVAILABLE:
                self._reset()
            raise grpc_error_to_api(exc) from exc

    def start_run(self, source: str, request_key: str | None, requested_by: int) -> dict:
        request = pb.StartRunRequest(source=source, request_key=request_key or str(uuid.uuid4()),
                                     trigger="manual", requested_by=str(requested_by))
        return run_to_dict(self._call("StartRun", request))

    def get_run(self, run_id: str) -> dict:
        return run_to_dict(self._call("GetRun", pb.GetRunRequest(run_id=run_id)))

    def get_latest_run(self, source: str) -> dict:
        return run_to_dict(self._call("GetLatestRun", pb.GetLatestRunRequest(source=source)))

    def status(self, timeout: float = 1.0) -> dict:
        reply = self._call("GetStatus", pb.GetStatusRequest(), timeout=timeout)
        return {"status": reply.status, "version": reply.version,
                "sources": {s.source: {"circuit_state": s.circuit_state,
                                       "consecutive_failures": s.consecutive_failures,
                                       "open_until": s.open_until or None, "running": s.running,
                                       "next_scheduled_run": s.next_scheduled_run or None}
                            for s in reply.sources}}

    def watch_run(self, run_id: str, timeout: float = 900.0) -> Iterator[dict]:
        """Server-streaming call; the long deadline covers the whole run."""
        try:
            for event in self.stub.WatchRun(pb.GetRunRequest(run_id=run_id), timeout=timeout,
                                            metadata=self._metadata()):
                yield {"run_id": event.run_id, "fetched": event.fetched, "stored": event.stored,
                       "errors": event.errors, "message": event.message, "status": event.status,
                       "finished": event.finished}
        except grpc.RpcError as exc:
            raise grpc_error_to_api(exc) from exc

    def close(self) -> None:
        if self._channel is not None:
            self._channel.close()
