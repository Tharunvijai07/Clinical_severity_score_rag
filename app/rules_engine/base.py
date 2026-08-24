# app/rules_engine/base.py
from abc import ABC, abstractmethod
from typing import Any, Optional
from pydantic import BaseModel, Field
from app.schemas.clinical_data import ExtractedRecord


class RuleResult(BaseModel):
    rule_name: str
    score: Optional[float] = None
    max_score: Optional[float] = None
    risk_band: str  # e.g., "low", "medium", "high", "indeterminate"
    missing_inputs: list[str] = Field(default_factory=list)
    inputs_used: dict[str, Any] = Field(default_factory=dict)
    applicable: bool = True
    reason_not_applicable: Optional[str] = None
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
