"""Common structure of an ETL run: steps, counters and progress reporting."""

from __future__ import annotations

import logging
from collections.abc import Callable
from contextlib import contextmanager
from dataclasses import dataclass, field

logger = logging.getLogger(__name__)


@dataclass
class RunContext:
    """Collects the counters of one run and forwards every change to ``on_progress``.

    A failing step is recorded and the run continues with the next step, so
    one broken dataset does not throw away the data of the others.
    """

    run_id: str
    source: str
    on_progress: Callable[["RunContext", str], None] = lambda ctx, message: None
    fetched: int = 0
    stored: int = 0
    errors: int = 0
    error_messages: list[str] = field(default_factory=list)
    steps: dict[str, dict] = field(default_factory=dict)

    def progress(self, message: str, *, fetched: int = 0, stored: int = 0, step: str | None = None) -> None:
        self.fetched += fetched
        self.stored += stored
        if step:
            info = self.steps.setdefault(step, {"status": "running", "fetched": 0, "stored": 0})
            info["fetched"] += fetched
            info["stored"] += stored
        self.on_progress(self, message)

    @contextmanager
    def step(self, name: str):
        self.steps[name] = {"status": "running", "fetched": 0, "stored": 0}
        self.on_progress(self, f"step {name} started")
        try:
            yield
        except Exception as exc:  # each step fails independently
            self.errors += 1
            message = f"{name}: {exc}"
            self.error_messages.append(message)
            self.steps[name].update(status="failed", error=str(exc)[:500])
            logger.exception("etl step failed", extra={"run_id": self.run_id, "source": self.source, "step": name})
            self.on_progress(self, f"step {name} failed: {exc}")
        else:
            self.steps[name]["status"] = "succeeded"
            self.on_progress(self, f"step {name} finished")

    @property
    def final_status(self) -> str:
        if self.errors == 0:
            return "succeeded"
        return "partial" if self.stored > 0 else "failed"


class BaseEtl:
    source: str = ""

    def run(self, ctx: RunContext) -> None:  # pragma: no cover - interface
        raise NotImplementedError
