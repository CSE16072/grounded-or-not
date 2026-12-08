"""Small result types shared by the checker and command-line interface."""

from dataclasses import dataclass
from enum import Enum


class Verdict(str, Enum):
    """Possible support classifications for a claim."""

    SUPPORTED = "SUPPORTED"
    NOT_SUPPORTED = "NOT_SUPPORTED"
    PARTIALLY_SUPPORTED = "PARTIALLY_SUPPORTED"


@dataclass(frozen=True)
class ClaimResult:
    """The verdict, explanation, and evidence for a single answer claim."""

    claim: str
    verdict: Verdict
    explanation: str
    evidence: tuple[str, ...] = ()
