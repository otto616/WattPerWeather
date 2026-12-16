"""FastAPI application of WattPerWeather (``uvicorn wpw.api.main:app``)."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from pathlib import Path

from fastapi import FastAPI
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import func, select

from wpw.api.errors import install_error_handlers
from wpw.api.grpc_client import IngestionClient
from wpw.api.middleware import install_request_middleware, usage_recorder
from wpw.api.routers import admin, analytics, auth, counties, etl, health, me, users
from wpw.api.security import hash_password
from wpw.api.services.cache import analytics_cache
from wpw.core.config import Settings, get_settings
from wpw.core.counties import seed_counties
from wpw.core.db import create_schema, init_engine, session_scope
from wpw.core.logging import configure_logging
from wpw.core.models import User

logger = logging.getLogger("wpw.api")

DESCRIPTION = """
**WattPerWeather** shows, for each of the 43 counties (comarques) of Catalonia,
where it is worth building solar panels, wind turbines or small hydropower
plants, by combining the weather (Open-Meteo) with the plants that already
exist or are planned (ICAEN open data).

* Authenticate with `POST /auth/login` and send `Authorization: Bearer <access_token>`.
* Every error has the same shape: `{"error": {"code", "message", "details", "request_id"}}`.
* Every analytical answer has a `data_quality` block saying how complete and how old its data is.
* Send `X-Request-ID` to correlate your calls with our logs (it is echoed back).

Data: Open-Meteo (CC BY 4.0) and Generalitat de Catalunya / ICAEN open data.
"""

TAGS = [
    {"name": "auth", "description": "Registration, login and JWT access / refresh tokens."},
    {"name": "users", "description": "Profiles and user management (role-based)."},
    {"name": "me", "description": "The current user's own resources (followed counties and alerts)."},
    {"name": "analytics", "description": "Cross-source insights. See docs/analytics.md for the formulas."},
    {"name": "counties", "description": "Reference data."},
    {"name": "etl", "description": "Manual ETL control (admin), backed by the internal gRPC ingestion service."},
    {"name": "admin", "description": "Raw data and usage statistics (admin)."},
    {"name": "health", "description": "Liveness and dependency status."},
]


def bootstrap_admin(settings: Settings) -> None:
    """Create the first administrator from ADMIN_EMAIL / ADMIN_PASSWORD if none exists."""
    if not settings.admin_email or not settings.admin_password:
        return
    with session_scope() as session:
        if session.scalar(select(func.count()).where(User.role == "admin")):
            return
        session.add(User(email=settings.admin_email.lower(), full_name="Administrator",
                         password_hash=hash_password(settings.admin_password), role="admin"))
    logger.info("initial administrator created")


def create_app(settings: Settings | None = None, *, init_database: bool = True,
               ingestion_client: IngestionClient | None = None) -> FastAPI:
    settings = settings or get_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        if init_database:
            settings.require_real_secrets("jwt_secret", "internal_grpc_token")  # refuse placeholders in production
            configure_logging("api", settings.log_level)
            init_engine(settings.database_url, settings.db_pool_size, settings.db_max_overflow)
            create_schema()
            with session_scope() as session:
                seed_counties(session)
            bootstrap_admin(settings)
            usage_recorder.start()
        yield
        usage_recorder.stop()
        app.state.ingestion.close()

    app = FastAPI(title="WattPerWeather API", version="1.0.0", description=DESCRIPTION, openapi_tags=TAGS,
                  lifespan=lifespan, docs_url=None, redoc_url=None)  # /docs is served locally, below
    app.state.ingestion = ingestion_client or IngestionClient(settings)
    analytics_cache.enabled = settings.analytics_cache_enabled
    analytics_cache.ttl = settings.analytics_cache_ttl_seconds

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,  # only the origins of our own UI
        allow_credentials=False,
        allow_methods=["GET", "POST", "PUT", "DELETE"],
        allow_headers=["Authorization", "Content-Type", "Idempotency-Key", "X-Request-ID"],
        expose_headers=["X-Request-ID", "Location", "Retry-After"],
    )
    # Swagger UI ships inside the package (no CDN), so /docs works offline: a classroom wifi or a VPN
    # that blocks cdn.jsdelivr.net would otherwise leave the page blank.
    app.mount("/docs-assets", StaticFiles(directory=Path(__file__).parent / "static" / "swagger"), name="docs-assets")

    @app.get("/docs", include_in_schema=False)
    def swagger_ui():
        return get_swagger_ui_html(openapi_url="/openapi.json", title="WattPerWeather API - Swagger UI",
                                   swagger_js_url="/docs-assets/swagger-ui-bundle.js",
                                   swagger_css_url="/docs-assets/swagger-ui.css",
                                   swagger_favicon_url="/docs-assets/favicon-32x32.png")

    install_request_middleware(app)
    install_error_handlers(app)
    for module in (health, auth, users, me, counties, analytics, etl, admin):
        app.include_router(module.router)
    return app

