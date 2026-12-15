from app.main import app

DOCUMENTED = ("/analytics", "/etl")


def _operations():
    spec = app.openapi()
    for path, methods in spec["paths"].items():
        if path.startswith(DOCUMENTED):
            for method, op in methods.items():
                yield method.upper(), path, op


def test_every_analytics_and_etl_endpoint_has_a_response_example():
    ops = list(_operations())
    assert len(ops) >= 9  # 6 analítics + 3 d'ETL
    for method, path, op in ops:
        ok = {code: r for code, r in op["responses"].items() if code in ("200", "202")}
        assert ok, f"{method} {path}: no success response"
        content = next(iter(ok.values())).get("content", {}).get("application/json", {})
        assert content.get("example") is not None, f"{method} {path}: missing response example"


def test_every_endpoint_explains_itself():
    for method, path, op in _operations():
        assert op.get("summary") and len(op.get("description", "")) > 40, f"{method} {path}: thin docs"


def test_analytics_docs_explain_how_to_read_the_metrics():
    text = " ".join(op.get("description", "") for _, p, op in _operations() if p.startswith("/analytics"))
    for word in ("index", "saturation", "opportunity", "data_quality"):
        assert word in text, f"the docs never explain '{word}'"
