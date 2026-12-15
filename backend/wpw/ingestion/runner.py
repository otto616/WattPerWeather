"""Run manager: starts ETL runs in background threads and streams their progress.

* Idempotent start: the ``request_key`` is unique in ``etl_runs``; repeating a
  key returns the run created by the first call.
* At most one run per source at a time.
* Every change of a run is written to the database (so the REST API can serve
  results and history even when this service is down) and published to the
  subscribers of ``WatchRun``.
"""

from __future__ import annotations

import logging
import queue
import threading
import uuid
from collections import defaultdict
from collections.abc import Callable, Iterator
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass

from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError

from wpw.core.db import iso, session_scope, utcnow
from wpw.core.logging import request_id_var
from wpw.core.models import EtlRun
from wpw.ingestion.etl.base import BaseEtl, RunContext

logger = logging.getLogger(__name__)

ACTIVE = ("queued", "running")
FINAL = ("succeeded", "partial", "failed")


class UnknownSourceError(ValueError):
    pass


class RunNotFoundError(LookupError):
    pass


class AlreadyRunningError(RuntimeError):
    def __init__(self, run_id: str):
        super().__init__(f"a run of this source is already in progress ({run_id})")
        self.run_id = run_id


@dataclass
class RunView:
    run_id: str
    source: str
    status: str
    fetched: int
    stored: int
    errors: int
    error: str
    started_at: str
    finished_at: str
    trigger: str
    reused: bool = False

    @classmethod
    def from_model(cls, run: EtlRun, reused: bool = False) -> "RunView":
        return cls(run.id, run.source, run.status, run.fetched, run.stored, run.errors,
                   run.error_message or "", iso(run.started_at) or "", iso(run.finished_at) or "",
                   run.trigger, reused)


@dataclass
class RunEventView:
    run_id: str
    fetched: int
    stored: int
    errors: int
    message: str
    status: str
    finished: bool


class RunManager:
    def __init__(self, etl_factories: dict[str, Callable[[], BaseEtl]], max_workers: int = 2):
        self.etl_factories = etl_factories
        self._executor = ThreadPoolExecutor(max_workers=max_workers, thread_name_prefix="etl")
        self._start_lock = threading.Lock()
        self._subscribers: dict[str, list[queue.Queue]] = defaultdict(list)
        self._sub_lock = threading.Lock()
        self._running_sources: set[str] = set()

    # --------------------------------------------------------------- lifecycle
    def recover_interrupted_runs(self) -> int:
        """Runs left 'running' by a crash or restart can never finish: close them."""
        with session_scope() as session:
            result = session.execute(
                update(EtlRun).where(EtlRun.status.in_(ACTIVE)).values(
                    status="failed", finished_at=utcnow(), error_message="interrupted by a service restart")
            )
            return result.rowcount or 0

    def shutdown(self) -> None:
        self._executor.shutdown(wait=False, cancel_futures=True)

    def is_running(self, source: str) -> bool:
        return source in self._running_sources

    # -------------------------------------------------------------- operations
    def start_run(self, source: str, request_key: str, trigger: str = "manual",
                  requested_by: str | None = None) -> RunView:
        if source not in self.etl_factories:
            raise UnknownSourceError(f"unknown source '{source}'; expected one of {sorted(self.etl_factories)}")
        if not request_key or len(request_key) > 100:
            raise ValueError("request_key is required (max 100 characters)")

        with self._start_lock:
            with session_scope() as session:
                existing = session.scalar(select(EtlRun).where(EtlRun.request_key == request_key))
                if existing is not None:
                    if existing.source != source:
                        raise ValueError("request_key already used for another source")
                    return RunView.from_model(existing, reused=True)
                active = session.scalar(
                    select(EtlRun).where(EtlRun.source == source, EtlRun.status.in_(ACTIVE)))
                if active is not None:
                    raise AlreadyRunningError(active.id)
                run = EtlRun(id=str(uuid.uuid4()), source=source, request_key=request_key,
                             status="queued", trigger=trigger, requested_by=requested_by, details={})
                session.add(run)
                try:
                    session.flush()
                except IntegrityError:  # same key inserted concurrently by another process
                    session.rollback()
                    existing = session.scalar(select(EtlRun).where(EtlRun.request_key == request_key))
                    return RunView.from_model(existing, reused=True)
                view = RunView.from_model(run)
            self._running_sources.add(source)

        self._executor.submit(self._execute, view.run_id, source, request_id_var.get())
        logger.info("etl run queued", extra={"run_id": view.run_id, "source": source, "trigger": trigger})
        return view

    def get_run(self, run_id: str) -> RunView:
        with session_scope() as session:
            run = session.get(EtlRun, run_id)
            if run is None:
                raise RunNotFoundError(run_id)
            return RunView.from_model(run)

    def get_latest_run(self, source: str) -> RunView:
        if source not in self.etl_factories:
            raise UnknownSourceError(source)
        with session_scope() as session:
            run = session.scalar(
                select(EtlRun).where(EtlRun.source == source).order_by(EtlRun.created_at.desc()).limit(1))
            if run is None:
                raise RunNotFoundError(source)
            return RunView.from_model(run)

    def watch(self, run_id: str, is_active: Callable[[], bool] = lambda: True,
              poll_seconds: float = 1.0) -> Iterator[RunEventView]:
        """Yield progress events until the run finishes (or the client leaves)."""
        channel: queue.Queue = queue.Queue()
        with self._sub_lock:
            self._subscribers[run_id].append(channel)
        try:
            current = self.get_run(run_id)
            finished = current.status in FINAL
            yield RunEventView(run_id, current.fetched, current.stored, current.errors,
                               f"status {current.status}", current.status, finished)
            while not finished and is_active():
                try:
                    event = channel.get(timeout=poll_seconds)
                except queue.Empty:
                    # Safety net: the run may have finished in another process.
                    current = self.get_run(run_id)
                    if current.status in FINAL:
                        event = RunEventView(run_id, current.fetched, current.stored, current.errors,
                                             f"run {current.status}", current.status, True)
                    else:
                        continue
                finished = event.finished
                yield event
        finally:
            with self._sub_lock:
                self._subscribers[run_id].remove(channel)
                if not self._subscribers[run_id]:
                    del self._subscribers[run_id]

    # ---------------------------------------------------------------- internals
    def _publish(self, event: RunEventView) -> None:
        with self._sub_lock:
            for channel in self._subscribers.get(event.run_id, []):
                channel.put(event)

    def _persist(self, ctx: RunContext, **fields) -> None:
        with session_scope() as session:
            session.execute(update(EtlRun).where(EtlRun.id == ctx.run_id).values(
                fetched=ctx.fetched, stored=ctx.stored, errors=ctx.errors,
                details={"steps": ctx.steps}, **fields))

    def _on_progress(self, ctx: RunContext, message: str) -> None:
        try:
            self._persist(ctx)
        except Exception:  # progress is best effort; the final state is retried below
            logger.exception("could not persist progress", extra={"run_id": ctx.run_id})
        self._publish(RunEventView(ctx.run_id, ctx.fetched, ctx.stored, ctx.errors, message, "running", False))

    def _execute(self, run_id: str, source: str, request_id: str) -> None:
        token = request_id_var.set(request_id if request_id != "-" else f"etl-{run_id[:8]}")
        ctx = RunContext(run_id=run_id, source=source, on_progress=self._on_progress)
        try:
            self._persist(ctx, status="running", started_at=utcnow())
            logger.info("etl run started", extra={"run_id": run_id, "source": source})
            etl = self.etl_factories[source]()
            etl.run(ctx)
            status = ctx.final_status
        except Exception as exc:  # never let an ETL failure escape the worker
            logger.exception("etl run crashed", extra={"run_id": run_id, "source": source})
            ctx.errors += 1
            ctx.error_messages.append(str(exc))
            status = "failed"
        error = "; ".join(ctx.error_messages)[:2000] or None
        try:
            self._persist(ctx, status=status, finished_at=utcnow(), error_message=error)
        except Exception:
            logger.exception("could not persist final state", extra={"run_id": run_id})
        finally:
            self._running_sources.discard(source)
        logger.info("etl run finished", extra={
            "run_id": run_id, "source": source, "status": status,
            "fetched": ctx.fetched, "stored": ctx.stored, "errors": ctx.errors})
        self._publish(RunEventView(run_id, ctx.fetched, ctx.stored, ctx.errors,
                                   f"run {status}" + (f": {error}" if error else ""), status, True))
        request_id_var.reset(token)
