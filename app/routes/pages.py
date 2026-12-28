"""Server-rendered pages."""

import json

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

from app.config import MAX_MESSAGE_CHARS, ROOT
from app.examples import EXAMPLES
from app.services.indicators import RULES
from ml.reputation import MODELS_DIR

DISCLAIMER = (
    "FraudLens provides automated risk indicators and educational safety guidance. It cannot "
    "guarantee that a message or website is safe or fraudulent. Always verify important "
    "communications through official channels."
)
templates = Jinja2Templates(directory=ROOT / "app" / "templates")
templates.env.globals |= {
    "disclaimer": DISCLAIMER,
    "author": "Meenakshi Singanamala",
    "repository": "https://github.com/meenakshi2776/fraudlens-scam-detection",
}
templates.env.filters["percent"] = lambda value: f"{100 * value:.1f}%"
router = APIRouter(include_in_schema=False)


def _metrics(name: str) -> dict:
    return json.loads((MODELS_DIR / name).read_text())


METRICS = {
    "text": _metrics("text_metrics.json"),
    "url": _metrics("url_metrics.json"),
    "risk": _metrics("risk_validation.json"),
}


def _page(request: Request, template: str, **context) -> HTMLResponse:
    context["history_hours"] = f"{request.app.state.settings.history_hours:g}"
    return templates.TemplateResponse(request, template, context)


@router.get("/")
def home(request: Request):
    return _page(request, "home.html", active="home")


@router.get("/message")
def message_checker(request: Request):
    examples = [e for e in EXAMPLES if e["kind"] == "message"]
    return _page(
        request, "message.html", active="message", examples=examples, max_chars=MAX_MESSAGE_CHARS
    )


@router.get("/url")
def url_checker(request: Request):
    examples = [e for e in EXAMPLES if e["kind"] == "url"]
    return _page(request, "url.html", active="url", examples=examples)


@router.get("/history")
def history(request: Request):
    return _page(request, "history.html", active="history")


@router.get("/how-it-works")
def how_it_works(request: Request):
    return _page(
        request,
        "how_it_works.html",
        active="how",
        metrics=METRICS,
        risk=request.app.state.settings.risk,
        rules=RULES,
        snapshot=request.app.state.engine.urls.known_phishing.as_of,
    )


@router.get("/about")
def about(request: Request):
    return _page(request, "about.html", active="about")


@router.get("/privacy")
def privacy(request: Request):
    return _page(request, "privacy.html", active="privacy")
