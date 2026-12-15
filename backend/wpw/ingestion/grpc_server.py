"""gRPC server of the ingestion service (Module E).

Only reachable on the internal Docker network. Every call must present the
shared secret in the ``x-internal-token`` metadata entry; the REST API's
request id travels in ``x-request-id`` and is attached to every log line.
"""

from __future__ import annotations

import hmac
import logging
from concurrent import futures

import grpc

from wpw.core.logging import request_id_var
from wpw.ingestion.runner import (
    AlreadyRunningError,
    RunEventView,
    RunManager,
    RunNotFoundError,
    RunView,
    UnknownSourceError,
)
from wpw_proto.ingestion.v1 import ingestion_pb2 as pb
from wpw_proto.ingestion.v1 import ingestion_pb2_grpc as pb_grpc

logger = logging.getLogger(__name__)
VERSION = "1.0.0"


def run_to_pb(run: RunView) -> pb.Run:
    return pb.Run(run_id=run.run_id, source=run.source, status=run.status, fetched=run.fetched,
                  stored=run.stored, error=run.error, started_at=run.started_at,
                  finished_at=run.finished_at, trigger=run.trigger, reused=run.reused)


def event_to_pb(event: RunEventView) -> pb.RunEvent:
    return pb.RunEvent(run_id=event.run_id, fetched=event.fetched, stored=event.stored,
                       message=event.message, finished=event.finished, status=event.status,
                       errors=event.errors)


class AuthInterceptor(grpc.ServerInterceptor):
    """Rejects calls without the shared secret and propagates the request id."""

    def __init__(self, token: str):
        self._token = token.encode()

        def deny(request, context):
            context.abort(grpc.StatusCode.UNAUTHENTICATED, "missing or invalid internal token")

        self._deny_unary = grpc.unary_unary_rpc_method_handler(deny)
        self._deny_stream = grpc.unary_stream_rpc_method_handler(deny)

    def intercept_service(self, continuation, handler_call_details):
        metadata = dict(handler_call_details.invocation_metadata or ())
        supplied = (metadata.get("x-internal-token") or "").encode()
        request_id_var.set(metadata.get("x-request-id") or "-")
        if not hmac.compare_digest(supplied, self._token):
            logger.warning("rejected grpc call", extra={"method": handler_call_details.method})
            return self._deny_stream if handler_call_details.method.endswith("WatchRun") else self._deny_unary
        return continuation(handler_call_details)


class IngestionServicer(pb_grpc.IngestionServicer):
    def __init__(self, manager: RunManager, status_provider):
        self.manager = manager
        self.status_provider = status_provider

    @staticmethod
    def _bind_request_id(context) -> None:
        # Handlers can run in a different thread from the interceptor.
        metadata = dict(context.invocation_metadata() or ())
        request_id_var.set(metadata.get("x-request-id") or "-")

    def StartRun(self, request, context):
        self._bind_request_id(context)
        try:
            run = self.manager.start_run(request.source, request.request_key,
                                         request.trigger or "manual", request.requested_by or None)
        except UnknownSourceError as exc:
            context.abort(grpc.StatusCode.NOT_FOUND, str(exc))
        except AlreadyRunningError as exc:
            context.abort(grpc.StatusCode.FAILED_PRECONDITION, str(exc))
        except ValueError as exc:
            context.abort(grpc.StatusCode.INVALID_ARGUMENT, str(exc))
        return run_to_pb(run)

    def GetRun(self, request, context):
        self._bind_request_id(context)
        try:
            return run_to_pb(self.manager.get_run(request.run_id))
        except RunNotFoundError:
            context.abort(grpc.StatusCode.NOT_FOUND, f"run {request.run_id} not found")

    def GetLatestRun(self, request, context):
        self._bind_request_id(context)
        try:
            return run_to_pb(self.manager.get_latest_run(request.source))
        except UnknownSourceError as exc:
            context.abort(grpc.StatusCode.INVALID_ARGUMENT, f"unknown source {exc}")
        except RunNotFoundError:
            context.abort(grpc.StatusCode.NOT_FOUND, f"source {request.source} has never run")

    def WatchRun(self, request, context):
        self._bind_request_id(context)
        try:
            self.manager.get_run(request.run_id)
        except RunNotFoundError:
            context.abort(grpc.StatusCode.NOT_FOUND, f"run {request.run_id} not found")
        for event in self.manager.watch(request.run_id, is_active=context.is_active):
            yield event_to_pb(event)

    def GetStatus(self, request, context):
        self._bind_request_id(context)
        return pb.ServiceStatus(status="ok", version=VERSION,
                                sources=[pb.SourceStatus(**s) for s in self.status_provider()])


def build_server(manager: RunManager, status_provider, token: str, port: int) -> grpc.Server:
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=16), interceptors=[AuthInterceptor(token)])
    pb_grpc.add_IngestionServicer_to_server(IngestionServicer(manager, status_provider), server)
    server.add_insecure_port(f"[::]:{port}")
    return server
