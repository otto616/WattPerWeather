import httpx
import pytest
import respx

from app.clients.http import ExternalSourceError, get_json

URL = "https://example.test/data"


@pytest.fixture
def client():
    with httpx.Client() as c:
        yield c


@respx.mock
def test_retries_on_503_then_succeeds(client):
    route = respx.get(URL).mock(side_effect=[
        httpx.Response(503), httpx.Response(503), httpx.Response(200, json={"ok": 1}),
    ])
    sleeps = []
    assert get_json(client, URL, sleep=sleeps.append) == {"ok": 1}
    assert route.call_count == 3
    assert sleeps == [0.5, 1.0]  # backoff exponencial


@respx.mock
def test_gives_up_after_max_attempts(client):
    route = respx.get(URL).mock(return_value=httpx.Response(500))
    with pytest.raises(ExternalSourceError):
        get_json(client, URL, max_attempts=3, sleep=lambda s: None)
    assert route.call_count == 3


@respx.mock
def test_does_not_retry_on_404(client):
    route = respx.get(URL).mock(return_value=httpx.Response(404))
    with pytest.raises(ExternalSourceError):
        get_json(client, URL, sleep=lambda s: None)
    assert route.call_count == 1


@respx.mock
def test_retries_on_429_and_on_timeout(client):
    route = respx.get(URL).mock(side_effect=[
        httpx.Response(429), httpx.ConnectTimeout("slow"), httpx.Response(200, json=[1]),
    ])
    assert get_json(client, URL, sleep=lambda s: None) == [1]
    assert route.call_count == 3


@respx.mock
def test_passes_an_explicit_timeout(client):
    route = respx.get(URL).mock(return_value=httpx.Response(200, json={}))
    get_json(client, URL, timeout=7.0, sleep=lambda s: None)
    assert route.calls.last.request.extensions["timeout"]["read"] == 7.0


@respx.mock
def test_invalid_json_is_an_external_error(client):
    respx.get(URL).mock(return_value=httpx.Response(200, content=b"<html>not json"))
    with pytest.raises(ExternalSourceError):
        get_json(client, URL, sleep=lambda s: None)
