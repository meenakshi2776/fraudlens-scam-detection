"""Loads the models once and exposes both analysers."""

from app.config import RiskSettings
from app.services.message_analysis import MessageAnalyser
from app.services.url_analysis import URLAnalyser
from ml.inference import TextModel, URLModel


class Engine:
    def __init__(self, risk: RiskSettings | None = None) -> None:
        risk = risk or RiskSettings()
        self.risk = risk
        self.urls = URLAnalyser(URLModel(), risk)
        self.messages = MessageAnalyser(TextModel(), self.urls, risk)
