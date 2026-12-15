from app.analytics.cache import ResultCache


def test_returns_the_cached_value_without_recomputing():
    cache, calls = ResultCache(ttl_seconds=60), []
    compute = lambda: calls.append(1) or {"v": len(calls)}
    assert cache.get_or_compute(("k",), compute) == {"v": 1}
    assert cache.get_or_compute(("k",), compute) == {"v": 1}
    assert len(calls) == 1


def test_different_keys_are_cached_separately():
    cache = ResultCache(ttl_seconds=60)
    assert cache.get_or_compute(("a",), lambda: 1) == 1
    assert cache.get_or_compute(("b",), lambda: 2) == 2


def test_entries_expire_after_the_ttl():
    now = [0.0]
    cache = ResultCache(ttl_seconds=10, clock=lambda: now[0])
    cache.get_or_compute(("k",), lambda: "old")
    now[0] = 11.0
    assert cache.get_or_compute(("k",), lambda: "new") == "new"


def test_clear_forces_a_recompute():
    cache = ResultCache(ttl_seconds=60)
    cache.get_or_compute(("k",), lambda: "old")
    cache.clear()
    assert cache.get_or_compute(("k",), lambda: "new") == "new"


def test_a_failing_computation_is_not_cached():
    cache = ResultCache(ttl_seconds=60)
    def boom():
        raise ValueError("x")
    try:
        cache.get_or_compute(("k",), boom)
    except ValueError:
        pass
    assert cache.get_or_compute(("k",), lambda: "ok") == "ok"


def test_the_cache_does_not_grow_without_limit():
    cache = ResultCache(ttl_seconds=60, max_entries=3)
    for i in range(10):
        cache.get_or_compute((i,), lambda i=i: i)
    assert len(cache) <= 3
