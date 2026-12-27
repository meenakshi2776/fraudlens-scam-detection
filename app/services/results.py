"""Result types shared by the message and URL analysers."""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Indicator:
    """A rule that fired. `weight` is its contribution to the rule score, 0 for notes."""

    id: str
    title: str
    explanation: str
    weight: float
    fragments: tuple[str, ...] = ()


@dataclass(frozen=True)
class Analysis:
    kind: str
    category: str
    score: int
    summary: str
    model_probability: float
    rule_score: float
    indicators: list[Indicator]
    notes: list[str]
    actions: list[str]
    uncertain: bool
    uncertainty_reasons: list[str]
    model_terms: list[dict] = field(default_factory=list)
    links: list[dict] = field(default_factory=list)
    details: dict = field(default_factory=dict)
