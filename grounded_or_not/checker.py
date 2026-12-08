"""Rule-based claim splitting and evidence matching.

The checker intentionally uses transparent lexical overlap rather than a model.
It is useful as a small baseline, not as a substitute for human review.
"""

from __future__ import annotations

import re
from collections import Counter

from .models import ClaimResult, Verdict

_WORD_RE = re.compile(r"[a-z]+(?:'[a-z]+)?|\d+(?:[.,/]\d+)*", re.IGNORECASE)
_STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "been", "being", "by",
    "for", "from", "had", "has", "have", "in", "into", "is", "it", "its",
    "of", "on", "or", "that", "the", "their", "there", "these", "this",
    "those", "to", "was", "were", "will", "with", "within", "but", "while",
}
_NEGATIONS = {"no", "not", "never", "none", "without"}
_CLAUSE_BREAK_RE = re.compile(
    r"\s*(?:,\s*)?(?:;|\bbut\b|\bhowever\b|\bwhereas\b|\balthough\b|\bwhile\b|\band\b)\s*",
    re.IGNORECASE,
)
_UNIT_WORDS = (
    "business days?", "working days?", "days?", "weeks?", "months?", "years?",
    "hours?", "minutes?", "seconds?", "percent", "%", "people", "persons?",
    "users", "items", "files", "pages", "dollars?", "euros?", "pounds?",
)
_DURATION_RE = re.compile(
    r"\b(\d+(?:\.\d+)?)\s+(" + "|".join(_UNIT_WORDS) + r")\b", re.IGNORECASE
)
_MONTHS = (
    "january|february|march|april|may|june|july|august|september|october|"
    "november|december|jan|feb|mar|apr|jun|jul|aug|sep|sept|oct|nov|dec"
)
_DATE_RE = re.compile(
    rf"\b(?:{_MONTHS})\.?\s+\d{{1,2}}(?:,?\s+\d{{4}})?\b|"
    rf"\b\d{{1,2}}\s+(?:{_MONTHS})\.?\s+\d{{4}}?\b|"
    r"\b\d{4}[-/]\d{1,2}[-/]\d{1,2}\b|\b\d{1,2}[-/]\d{1,2}[-/]\d{2,4}\b",
    re.IGNORECASE,
)


def _tokens(text: str) -> list[str]:
    return [token.casefold() for token in _WORD_RE.findall(text)]


def _content_tokens(text: str) -> list[str]:
    return [token for token in _tokens(text) if token not in _STOPWORDS]


def split_claims(answer: str) -> list[str]:
    """Split an answer into sentence-like claims, ignoring empty fragments.

    Sentence punctuation, newlines, and semicolons make claim boundaries.
    Conjunctions are retained here so a compound sentence remains one claim;
    the checker evaluates its coordinated clauses separately internally.
    """
    if not answer or not answer.strip():
        return []
    fragments = re.split(r"(?<=[.!?])\s+|[\r\n]+", answer.strip())
    claims: list[str] = []
    for fragment in fragments:
        # Semicolons reliably separate complete points in the intended input.
        for part in fragment.split(";"):
            cleaned = part.strip(" \t\r\n-•")
            if cleaned:
                claims.append(cleaned)
    return claims


def _split_clauses(claim: str) -> list[str]:
    return [part.strip(" ,") for part in _CLAUSE_BREAK_RE.split(claim) if part.strip(" ,")]


def _details(text: str) -> tuple[set[str], set[str], set[str]]:
    """Return normalized dates, quantities-with-units, and bare numbers."""
    dates = {re.sub(r"\s+", " ", match.group(0).casefold()).strip(".,") for match in _DATE_RE.finditer(text)}
    durations = {
        f"{float(number):g} {re.sub(r'\s+', ' ', unit.casefold()).rstrip('s')}"
        for number, unit in _DURATION_RE.findall(text)
    }
    # Do not double count numbers already captured as dates or unit quantities.
    masked = _DATE_RE.sub(" ", text)
    masked = _DURATION_RE.sub(" ", masked)
    bare_numbers = set(re.findall(r"\b\d+(?:\.\d+)?\b", masked))
    return dates, durations, bare_numbers


def _detail_conflicts(clause: str, reference: str, lexical_score: float) -> list[str]:
    claim_dates, claim_durations, claim_numbers = _details(clause)
    ref_dates, ref_durations, ref_numbers = _details(reference)
    conflicts: list[str] = []
    if claim_dates and ref_dates and not claim_dates.issubset(ref_dates):
        conflicts.append("the date in the claim differs from the reference")
    if claim_durations and ref_durations and not claim_durations.issubset(ref_durations):
        conflicts.append("the quantity or duration in the claim differs from the reference")
    if claim_numbers and ref_numbers and not claim_numbers.issubset(ref_numbers):
        conflicts.append("a number in the claim differs from the reference")
    claim_is_negative = bool(_NEGATIONS.intersection(_tokens(clause)))
    reference_is_negative = bool(_NEGATIONS.intersection(_tokens(reference)))
    if lexical_score >= 0.5 and claim_is_negative != reference_is_negative:
        conflicts.append("the claim reverses the reference's stated polarity")
    return conflicts


def _best_evidence(clause: str, reference_sentences: list[str]) -> tuple[float, str | None]:
    claim_tokens = _content_tokens(clause)
    if not claim_tokens:
        return 0.0, None
    claim_counts = Counter(claim_tokens)
    best_score = 0.0
    best_sentence: str | None = None
    for sentence in reference_sentences:
        ref_counts = Counter(_content_tokens(sentence))
        matched = sum(min(count, ref_counts[token]) for token, count in claim_counts.items())
        score = matched / len(claim_tokens)
        if score > best_score:
            best_score, best_sentence = score, sentence
    return best_score, best_sentence


def _assess_clause(clause: str, reference: str, reference_sentences: list[str]) -> tuple[Verdict, str, str | None]:
    score, evidence = _best_evidence(clause, reference_sentences)
    # Compare details against the closest matching sentence, so unrelated values
    # elsewhere in a long reference do not create spurious contradictions.
    detail_reference = evidence if evidence is not None else reference
    conflicts = _detail_conflicts(clause, detail_reference, score)
    if conflicts:
        return Verdict.NOT_SUPPORTED, "; ".join(conflicts) + ".", evidence
    if score >= 0.8:
        return Verdict.SUPPORTED, f"The reference contains the claim's key terms ({score:.0%} lexical coverage) and no detected numeric or date conflict.", evidence
    if score >= 0.35:
        return Verdict.PARTIALLY_SUPPORTED, f"Some key terms appear in the reference ({score:.0%} lexical coverage), but the full claim is not matched.", evidence
    return Verdict.NOT_SUPPORTED, f"The reference provides little matching wording ({score:.0%} lexical coverage).", evidence


def check_answer(reference: str, answer: str) -> list[ClaimResult]:
    """Check each answer claim and explain its deterministic verdict."""
    claims = split_claims(answer)
    if not claims:
        return []
    reference_sentences = split_claims(reference or "")
    results: list[ClaimResult] = []
    for claim in claims:
        clauses = _split_clauses(claim)
        assessed = [_assess_clause(clause, reference or "", reference_sentences) for clause in clauses]
        supported_count = sum(v == Verdict.SUPPORTED for v, _, _ in assessed)
        unsupported_count = sum(v == Verdict.NOT_SUPPORTED for v, _, _ in assessed)
        if len(assessed) == 1:
            verdict = assessed[0][0]
        elif supported_count == len(assessed):
            verdict = Verdict.SUPPORTED
        elif unsupported_count == len(assessed):
            verdict = Verdict.NOT_SUPPORTED
        else:
            verdict = Verdict.PARTIALLY_SUPPORTED
        explanations = [explanation for _, explanation, _ in assessed]
        evidence = tuple(dict.fromkeys(snippet for _, _, snippet in assessed if snippet))
        results.append(ClaimResult(claim, verdict, " ".join(explanations), evidence))
    return results
