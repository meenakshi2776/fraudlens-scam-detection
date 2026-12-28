"""Settings read from environment variables. See .env.example."""

import os
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _number(name: str, default: float) -> float:
    raw = os.environ.get(name, "")
    try:
        return float(raw) if raw else default
    except ValueError as error:
        raise ValueError(f"{name} must be a number, got {raw!r}") from error


@dataclass(frozen=True)
class RiskSettings:
    """Weights and cut-offs for the 0-100 risk score, documented in docs/ml_pipeline.md."""

    model_weight: float = field(default_factory=lambda: _number("RISK_MODEL_WEIGHT", 0.55))
    medium: float = field(default_factory=lambda: _number("RISK_THRESHOLD_MEDIUM", 40))
    high: float = field(default_factory=lambda: _number("RISK_THRESHOLD_HIGH", 56))
    critical: float = field(default_factory=lambda: _number("RISK_THRESHOLD_CRITICAL", 75))

    def __post_init__(self) -> None:
        if not 0 < self.model_weight < 1:
            raise ValueError("RISK_MODEL_WEIGHT must be between 0 and 1")
        if not 0 < self.medium < self.high < self.critical < 100:
            raise ValueError("Risk thresholds must increase from medium to critical, below 100")


@dataclass(frozen=True)
class Settings:
    database_path: Path = field(
        default_factory=lambda: Path(os.environ.get("DATABASE_PATH") or ROOT / "fraudlens.db")
    )
    history_hours: float = field(default_factory=lambda: _number("HISTORY_HOURS", 24))
    secure_cookies: bool = field(
        default_factory=lambda: os.environ.get("SECURE_COOKIES", "false").lower() == "true"
    )
    list_refresh_hours: float = field(
        default_factory=lambda: _number("PHISHING_LIST_REFRESH_HOURS", 24)
    )
    risk: RiskSettings = field(default_factory=RiskSettings)


MAX_MESSAGE_CHARS = 5000
MIN_MESSAGE_CHARS = 8
