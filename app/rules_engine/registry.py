# app/rules_engine/registry.py
from app.rules_engine.base import ClinicalRule, RuleResult
from app.rules_engine.news2 import NEWS2
from app.rules_engine.qsofa import QSOFA
from app.rules_engine.curb65 import CURB65
from app.rules_engine.child_pugh import ChildPugh
from app.schemas.clinical_data import ExtractedRecord

ALL_RULES: list[ClinicalRule] = [
    NEWS2(),
    QSOFA(),
    CURB65(),
    ChildPugh(),
]


def register_rule(rule: ClinicalRule) -> None:
    """Register a new custom clinical rule into the global rules registry."""
    ALL_RULES.append(rule)


def run_applicable_rules(record: ExtractedRecord) -> list[RuleResult]:
    """Execute all registered clinical rules that are applicable to the given record."""
    results: list[RuleResult] = []
    for rule in ALL_RULES:
        if rule.is_applicable(record):
            results.append(rule.compute(record))
    return results
