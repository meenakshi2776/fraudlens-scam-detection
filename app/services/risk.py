"""Risk scoring.

score = 100 * (w * model probability + (1 - w) * rule score)

The rule score combines indicator weights as 1 - product(1 - weight): each extra
indicator adds to it, with diminishing effect, and it never passes 1. Because the
model carries only part of the weight, it cannot push a message into High or
Critical by itself.
"""

from collections.abc import Iterable
from math import prod

from app.config import RiskSettings

LOW, MEDIUM, HIGH, CRITICAL = "Low Risk", "Medium Risk", "High Risk", "Critical Risk"
CATEGORIES = (LOW, MEDIUM, HIGH, CRITICAL)


def combine_rules(weights: Iterable[float]) -> float:
    return 1 - prod(1 - weight for weight in weights)


def risk_score(probability: float, rule_score: float, settings: RiskSettings) -> int:
    weight = settings.model_weight
    return round(100 * (weight * probability + (1 - weight) * rule_score))


def categorise(score: float, settings: RiskSettings) -> str:
    if score >= settings.critical:
        return CRITICAL
    if score >= settings.high:
        return HIGH
    if score >= settings.medium:
        return MEDIUM
    return LOW
