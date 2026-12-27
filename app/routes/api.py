"""JSON API used by the web pages."""

import secrets
from dataclasses import asdict

from fastapi import APIRouter, HTTPException, Request, Response

from app.schemas import Category, Kind, MessageRequest, URLRequest
from app.services.history import make_excerpt
from app.services.message_analysis import InvalidMessage
from app.services.results import Analysis
from ml.url.parse import InvalidURL

SESSION_COOKIE = "fraudlens_session"
router = APIRouter(prefix="/api")


def _session(request: Request, response: Response) -> str:
    token = request.cookies.get(SESSION_COOKIE, "")
    if not 20 <= len(token) <= 100:
        token = secrets.token_urlsafe(32)
        response.set_cookie(
            SESSION_COOKIE,
            token,
            httponly=True,
            samesite="strict",
            secure=request.app.state.settings.secure_cookies,
        )
    return token


def _finish(
    request: Request, response: Response, analysis: Analysis, text: str, save_excerpt: bool
) -> dict:
    excerpt = make_excerpt(analysis.kind, text, analysis.details) if save_excerpt else None
    token = _session(request, response)
    scan_id = request.app.state.history.add(token, analysis, excerpt)
    return {"id": scan_id, **asdict(analysis)}


@router.get("/health")
def health() -> dict:
    return {"status": "ok"}


@router.post("/messages/analyze")
def analyse_message(body: MessageRequest, request: Request, response: Response) -> dict:
    try:
        analysis = request.app.state.engine.messages.analyse(body.text)
    except InvalidMessage as error:
        raise HTTPException(422, str(error)) from error
    return _finish(request, response, analysis, body.text, body.save_excerpt)


@router.post("/urls/analyze")
def analyse_url(body: URLRequest, request: Request, response: Response) -> dict:
    try:
        analysis = request.app.state.engine.urls.analyse(body.url)
    except InvalidURL as error:
        raise HTTPException(422, str(error)) from error
    return _finish(request, response, analysis, body.url, body.save_excerpt)


@router.get("/history")
def list_history(
    request: Request, q: str = "", category: Category | None = None, kind: Kind | None = None
) -> dict:
    token = request.cookies.get(SESSION_COOKIE)
    if not token:
        return {"scans": []}
    return {"scans": request.app.state.history.search(token, q[:200], category, kind)}


@router.delete("/history/{scan_id}")
def delete_scan(scan_id: str, request: Request) -> dict:
    token = request.cookies.get(SESSION_COOKIE, "")
    if not request.app.state.history.delete(token, scan_id):
        raise HTTPException(404, "That scan no longer exists.")
    return {"deleted": 1}


@router.delete("/history")
def clear_history(request: Request) -> dict:
    token = request.cookies.get(SESSION_COOKIE, "")
    return {"deleted": request.app.state.history.clear(token)}
