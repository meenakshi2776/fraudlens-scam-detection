"""FraudLens web application.

Run locally with: uvicorn app.main:app --reload
"""

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException

from app.config import ROOT, Settings
from app.database import Database
from app.routes import api, pages
from app.services.engine import Engine
from app.services.history import History
from app.services.list_refresh import start_refresher

logger = logging.getLogger("fraudlens")
MAX_BODY_BYTES = 200_000
SECURITY_HEADERS = {
    "Content-Security-Policy": (
        "default-src 'self'; img-src 'self' data:; object-src 'none'; base-uri 'none'; "
        "form-action 'self'; frame-ancestors 'none'"
    ),
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
}


def create_app(settings: Settings | None = None, engine: Engine | None = None) -> FastAPI:
    settings = settings or Settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        app.state.settings = settings
        app.state.engine = engine or Engine(settings.risk)
        app.state.history = History(Database(settings.database_path), settings.history_hours)
        app.state.history.purge_expired()
        stop_refresh = None
        if settings.list_refresh_hours > 0:
            urls = app.state.engine.urls
            stop_refresh = start_refresher(
                urls.known_phishing, urls.popular, settings.list_refresh_hours
            )
        yield
        if stop_refresh:
            stop_refresh.set()

    app = FastAPI(
        title="FraudLens",
        description="Everyday scam and fraud detection assistant by Meenakshi Singanamala.",
        version="1.1.0",
        lifespan=lifespan,
        docs_url=None,
        redoc_url=None,
    )

    @app.middleware("http")
    async def protect(request: Request, call_next):
        length = request.headers.get("content-length", "0")
        if not length.isdigit() or int(length) > MAX_BODY_BYTES:
            response = JSONResponse({"detail": "That is too much text to check."}, 413)
        else:
            response = await call_next(request)
        response.headers.update(SECURITY_HEADERS)
        if request.url.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"
        return response

    @app.exception_handler(RequestValidationError)
    async def invalid_request(request: Request, error: RequestValidationError):
        # The default response echoes the submitted text back, so it is replaced.
        return JSONResponse({"detail": "The request was not in the expected format."}, 422)

    @app.exception_handler(HTTPException)
    async def http_error(request: Request, error: HTTPException):
        if request.url.path.startswith("/api/") or error.status_code != 404:
            return JSONResponse({"detail": error.detail}, error.status_code)
        page = pages.templates.TemplateResponse(
            request, "not_found.html", {"active": "", "history_hours": ""}, status_code=404
        )
        return page

    @app.exception_handler(Exception)
    async def unexpected_error(request: Request, error: Exception):
        # Log the type and route only: exception text can contain what a user pasted.
        logger.error("%s on %s", type(error).__name__, request.url.path)
        return JSONResponse({"detail": "Something went wrong. Please try again."}, 500)

    app.include_router(api.router)
    app.include_router(pages.router)
    app.mount("/static", StaticFiles(directory=ROOT / "app" / "static"), name="static")
    return app


app = create_app()
