import pytest

from app.config import RiskSettings
from app.services.risk import CRITICAL, HIGH, LOW, MEDIUM, categorise, combine_rules, risk_score

RISK = RiskSettings(model_weight=0.55, medium=45, high=56, critical=75)


def test_score_bounds():
    assert risk_score(0, 0, RISK) == 0
    assert risk_score(1, 1, RISK) == 100


def test_model_alone_cannot_reach_high():
    assert categorise(risk_score(1, 0, RISK), RISK) == MEDIUM


def test_more_indicators_never_lower_the_rule_score():
    assert combine_rules([]) == 0
    assert combine_rules([0.3]) < combine_rules([0.3, 0.2]) < combine_rules([0.3, 0.2, 0.7]) < 1


@pytest.mark.parametrize(
    ("score", "category"),
    [
        (0, LOW),
        (44, LOW),
        (45, MEDIUM),
        (55, MEDIUM),
        (56, HIGH),
        (74, HIGH),
        (75, CRITICAL),
        (100, CRITICAL),
    ],
)
def test_category_edges(score, category):
    assert categorise(score, RISK) == category


def test_settings_come_from_the_environment(monkeypatch):
    monkeypatch.setenv("RISK_THRESHOLD_MEDIUM", "30")
    assert RiskSettings().medium == 30


@pytest.mark.parametrize(
    "values", [{"medium": 80}, {"model_weight": 1.5}, {"critical": 120}, {"high": 90}]
)
def test_inconsistent_settings_are_rejected(values):
    with pytest.raises(ValueError):
        RiskSettings(**values)


def test_non_numeric_setting_names_the_variable(monkeypatch):
    monkeypatch.setenv("RISK_THRESHOLD_HIGH", "lots")
    with pytest.raises(ValueError, match="RISK_THRESHOLD_HIGH"):
        RiskSettings()
