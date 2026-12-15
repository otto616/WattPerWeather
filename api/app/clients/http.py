"""Crides a APIs externes amb timeout explícit i reintents amb backoff exponencial.

Es reintenten els errors transitoris (timeout, errors de xarxa, 5xx i 429).
Els errors de client (la resta de 4xx) no es reintenten.
"""
import logging
import time
from collections.abc import Callable
from typing import Any

import httpx

log = logging.getLogger("wpw.http")


class ExternalSourceError(Exception):
    """Una font externa no ha respost de manera utilitzable."""


def _is_transient(status: int) -> bool:
    return status == 429 or status >= 500


def get_json(
    client: httpx.Client,
    url: str,
    params: dict | None = None,
    *,
    timeout: float = 10.0,
    max_attempts: int = 3,
    base_delay: float = 0.5,
    sleep: Callable[[float], None] = time.sleep,
) -> Any:
    last_error = "unknown error"
    for attempt in range(1, max_attempts + 1):
        try:
            response = client.get(url, params=params, timeout=timeout)
        except httpx.TransportError as exc:  # timeouts i errors de xarxa
            last_error = f"{type(exc).__name__}"
        else:
            if response.status_code < 400:
                try:
                    return response.json()
                except ValueError as exc:
                    raise ExternalSourceError(f"invalid JSON from {url}") from exc
            if not _is_transient(response.status_code):
                raise ExternalSourceError(f"HTTP {response.status_code} from {url}")
            last_error = f"HTTP {response.status_code}"
        if attempt < max_attempts:
            delay = base_delay * 2 ** (attempt - 1)
            log.warning("retrying %s after %s (attempt %d/%d)", url, last_error, attempt, max_attempts)
            sleep(delay)
    raise ExternalSourceError(f"{last_error} from {url} after {max_attempts} attempts")
