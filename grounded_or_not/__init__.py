"""Deterministic, explainable checks for answer claims against a reference."""

from .checker import check_answer, split_claims
from .models import ClaimResult, Verdict

__all__ = ["ClaimResult", "Verdict", "check_answer", "split_claims"]
