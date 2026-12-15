"""One error format for the whole API.

Every error response has the shape::

    {"error": {"code": "not_found", "message": "...", "details": [...], "request_id": "..."}}
"""

from __future__ import annotations

import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from wpw.core.logging import request_id_var

logger = logging.getLogger(__name__)

DEFAULT_CODES = {
    400: "bad_request",
    401: "unauthorized",
    403: "forbidden",
    404: "not_found",
    405: "method_not_allowed",
    409: "conflict",
    422: "validation_error",
    429: "rate_limited",
    500: "internal_error",
    502: "bad_gateway",
    503: "service_unavailable",
    504: "gateway_timeout",
}


class ApiError(Exception):
    def __init__(self, status: int, message: str, code: str | None = None, details: list | None = None,
                 headers: dict | None = None):
        super().__init__(message)
        self.status = status
        self.message = message
        self.code = code or DEFAULT_CODES.get(status, "error")
        self.details = details or []
        self.headers = headers


def error_body(status: int, code: str, message: str, details: list | None = None) -> dict:
    return {"error": {"code": code, "message": message, "details": details or [],
                      "request_id": request_id_var.get()}}


ERROR_SCHEMA = {
    "type": "object",
    "properties": {
        "error": {
            "type": "object",
            "properties": {
                "code": {"type": "string", "example": "not_found"},
                "message": {"type": "string", "example": "County 99 not found"},
                "details": {"type": "array", "items": {"type": "object"}},
                "request_id": {"type": "string", "example": "5f0c2a1e-8d0f-4a52-9a43-0c6f6c1d1c11"},
            },
        }
    },
}


def error_responses(*statuses: int) -> dict:
    """OpenAPI ``responses`` entries for the given error statuses."""
    return {s: {"description": DEFAULT_CODES.get(s, "error").replace("_", " "),
                "content": {"application/json": {"schema": ERROR_SCHEMA}}} for s in statuses}


def install_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(ApiError)
    async def api_error(request: Request, exc: ApiError):
        return JSONResponse(error_body(exc.status, exc.code, exc.message, exc.details),
                            status_code=exc.status, headers=exc.headers)

    @app.exception_handler(StarletteHTTPException)
    async def http_error(request: Request, exc: StarletteHTTPException):
        code = DEFAULT_CODES.get(exc.status_code, "error")
        return JSONResponse(error_body(exc.status_code, code, str(exc.detail)),
                            status_code=exc.status_code, headers=getattr(exc, "headers", None))

    @app.exception_handler(RequestValidationError)
    async def validation_error(request: Request, exc: RequestValidationError):
        details = [
            {"field": ".".join(str(p) for p in err.get("loc", []) if p != "body"),
             "location": (err.get("loc") or ["?"])[0],
             "message": err.get("msg"), "type": err.get("type")}
            for err in exc.errors()
        ]
        # Input values are not echoed back: they may contain passwords.
        return JSONResponse(error_body(400, "validation_error", "Invalid request parameters", details),
                            status_code=400)

    @app.exception_handler(Exception)
    async def unexpected_error(request: Request, exc: Exception):
        logger.exception("unhandled error", extra={"path": request.url.path})
        return JSONResponse(error_body(500, "internal_error", "Unexpected server error"), status_code=500)
