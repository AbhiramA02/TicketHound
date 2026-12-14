"""Phase 0 API.

One route: health. There is no catalog. DEMO_MODE only records that this
process is allowed to serve fixtures later. It does not invent listings.
"""

import logging
from enum import StrEnum

import psycopg
from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from app.config import Settings, get_settings

logger = logging.getLogger("tickethound")


class DataStatus(StrEnum):
    LIVE = "LIVE"
    CACHED = "CACHED"
    DEMO = "DEMO"
    UNAVAILABLE = "UNAVAILABLE"


class HealthData(BaseModel):
    status: str
    database: str
    demo_mode: bool


class ResponseMeta(BaseModel):
    data_status: DataStatus
    demo_mode: bool
    warning: str | None = None


class HealthResponse(BaseModel):
    data: HealthData
    meta: ResponseMeta


def database_status() -> str:
    """Return ok or error. Do not log the exception: drivers can echo the URL."""
    try:
        with psycopg.connect(get_settings().database_url, connect_timeout=2) as connection:
            connection.execute("SELECT 1")
    except Exception as exc:
        logger.warning("database health check failed (%s)", type(exc).__name__)
        return "error"
    return "ok"


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="TicketHound API",
        version="0.1.0",
        summary="Phase 0. Health only. No ticket listings.",
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list(),
        allow_credentials=False,
        allow_methods=["GET"],
        allow_headers=["Accept"],
    )

    @app.get("/")
    def root() -> dict[str, str]:
        return {"service": "tickethound", "health": "/api/v1/health", "docs": "/docs"}

    @app.get("/api/v1/health", response_model=HealthResponse)
    def health(
        settings: Settings = Depends(get_settings),
        db_status: str = Depends(database_status),
    ) -> HealthResponse | JSONResponse:
        database_ok = db_status == "ok"
        if database_ok and settings.demo_mode:
            status = DataStatus.DEMO
            warning = "Phase 0 has no ticket listings. DEMO names this running mode."
        elif not database_ok:
            status = DataStatus.UNAVAILABLE
            warning = "Postgres is unreachable."
        else:
            status = DataStatus.UNAVAILABLE
            warning = "DEMO_MODE is off, and Phase 0 has no live provider."
        body = HealthResponse(
            data=HealthData(
                status="ok" if database_ok else "degraded",
                database="ok" if database_ok else "error",
                demo_mode=settings.demo_mode,
            ),
            meta=ResponseMeta(
                data_status=status,
                demo_mode=settings.demo_mode,
                warning=warning,
            ),
        )
        if not database_ok:
            return JSONResponse(status_code=503, content=body.model_dump(mode="json"))
        return body

    return app


app = create_app()
