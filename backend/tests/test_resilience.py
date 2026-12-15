"""Timeouts, retries with exponential backoff and the circuit breaker (N1)."""

import httpx
import pytest

from wpw.ingestion.http_client import CircuitBreaker, CircuitOpenError, ResilientClient, SourceError


def make_client(responses, breaker=None, sleeps=None):
    calls = []

    def handler(request):
        calls.append(request)
        item = responses[min(len(calls) - 1, len(responses) - 1)]
        if isinstance(item, Exception):
            raise item
        return item

    sleeps = sleeps if sleeps is not None else []
    client = ResilientClient("test", transport=httpx.MockTransport(handler), max_attempts=4, backoff_base=1,
                             min_interval=0, breaker=breaker or CircuitBreaker(3, 60), sleep=sleeps.append)
    return client, calls


def test_transient_errors_are_retried_with_exponential_backoff():
    sleeps = []
    client, calls = make_client([httpx.Response(503), httpx.ConnectTimeout("slow"), httpx.Response(200, json={"ok": 1})],
                                sleeps=sleeps)
    assert client.get_json("https://example.org/x") == {"ok": 1}
    assert len(calls) == 3
    # attempt 1 -> ~1 s, attempt 2 -> ~2 s (jitter keeps each in [50 %, 100 %])
    assert 0.5 <= sleeps[0] <= 1 and 1 <= sleeps[1] <= 2


def test_429_honours_retry_after():
    sleeps = []
    client, _ = make_client([httpx.Response(429, headers={"Retry-After": "7"}), httpx.Response(200, json=[])],
                            sleeps=sleeps)
    client.get_json("https://example.org/x")
    assert sleeps == [7.0]


def test_client_errors_are_not_retried():
    client, calls = make_client([httpx.Response(404, text="no such dataset")])
    with pytest.raises(SourceError) as error:
        client.get_json("https://example.org/x")
    assert error.value.status == 404 and len(calls) == 1
    assert client.breaker.consecutive_failures == 0  # our bad request says nothing about the source


def test_circuit_opens_after_repeated_failures_then_half_opens():
    clock = [0.0]
    breaker = CircuitBreaker(failure_threshold=2, cooldown_seconds=60, clock=lambda: clock[0])
    client, calls = make_client([httpx.Response(500)], breaker=breaker)
    for _ in range(2):
        with pytest.raises(SourceError):
            client.get_json("https://example.org/x")
    assert breaker.state == "open"
    attempts = len(calls)
    with pytest.raises(CircuitOpenError):
        client.get_json("https://example.org/x")
    assert len(calls) == attempts  # the source was not contacted

    clock[0] = 61  # cool-down over: one trial call is allowed
    with pytest.raises(SourceError):
        client.get_json("https://example.org/x")
    assert breaker.state == "open"  # the trial failed, so it opens again


def test_grpc_client_maps_status_and_resets_channel_when_unavailable():
    import grpc

    from wpw.api.grpc_client import IngestionClient
    from wpw.core.config import Settings

    class Unavailable(grpc.RpcError):
        def code(self):
            return grpc.StatusCode.UNAVAILABLE

        def details(self):
            return "connection refused"

    class Stub:
        def GetStatus(self, *args, **kwargs):
            raise Unavailable()

    client = IngestionClient(Settings(internal_grpc_token="test-internal-token"))
    client._stub = Stub()
    with pytest.raises(Exception) as error:
        client.status()
    assert error.value.status == 503 and error.value.code == "service_unavailable"
    assert client._stub is None  # next call opens a fresh channel
