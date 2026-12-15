"""The statement asks for example responses on every documented endpoint."""

from wpw.api.main import create_app


def _resolve(schema: dict, components: dict) -> dict:
    ref = schema.get("$ref") or schema.get("items", {}).get("$ref")
    return components[ref.split("/")[-1]] if ref else schema


def test_every_endpoint_with_a_body_documents_an_example_response():
    spec = create_app(init_database=False).openapi()
    components = spec["components"]["schemas"]
    missing = []
    for path, operations in spec["paths"].items():
        for method, operation in operations.items():
            for status, response in operation["responses"].items():
                if not status.startswith("2"):
                    continue
                for content in response.get("content", {}).values():
                    schema = content.get("schema", {})
                    documented = ("example" in content or "examples" in content or "example" in schema
                                  or "example" in _resolve(schema, components))
                    if not documented:
                        missing.append(f"{method.upper()} {path}")
    assert not missing, "no example response for: " + ", ".join(sorted(set(missing)))
