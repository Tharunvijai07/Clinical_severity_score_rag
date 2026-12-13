from abc import ABC, abstractmethod
from typing import Any, Callable, Optional
from pydantic import BaseModel, Field
from app.schemas.clinical_data import ExtractedRecord


class RuleResult(BaseModel):
    rule_name: str
    score: Optional[float] = None
    max_score: Optional[float] = None
    risk_band: str  # "low", "low-medium" (NEWS2 only), "medium", "high", "indeterminate"
    missing_inputs: list[str] = Field(default_factory=list)
    inputs_used: dict[str, Any] = Field(default_factory=dict)
    applicable: bool = True
    reason_not_applicable: Optional[str] = None
    # Score range still possible given the missing inputs: (score with every missing input
    # at its lowest value, score with every missing input at its highest value).
    possible_score_range: Optional[tuple[float, float]] = None
    flags: list[str] = Field(default_factory=list)
    version: str = "1.0.0"


class ClinicalRule(ABC):
    name: str
    version: str = "1.0.0"

    @abstractmethod
    def is_applicable(self, record: ExtractedRecord) -> bool:
        ...

    @abstractmethod
    def compute(self, record: ExtractedRecord) -> RuleResult:
        ...


def resolve_band(
    known_score: float,
    missing_min: float,
    missing_max: float,
    band_fn: Callable[[float], str],
) -> tuple[Optional[float], str, tuple[float, float]]:
    """
    Decide the risk band when some inputs are missing.

    A missing input is never silently scored as normal. The band is reported only if
    every value the missing inputs could take leads to the same band; otherwise the
    result is "indeterminate" and no score is reported.

    Returns (score or None, band, (lowest possible score, highest possible score)).
    """
    low = known_score + missing_min
    high = known_score + missing_max
    band_low, band_high = band_fn(low), band_fn(high)
    if band_low != band_high:
        return None, "indeterminate", (low, high)
    score = low if low == high else None
    return score, band_low, (low, high)
