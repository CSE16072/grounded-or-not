from grounded_or_not import Verdict, check_answer, split_claims


def verdict(reference: str, answer: str) -> Verdict:
    results = check_answer(reference, answer)
    assert len(results) == 1
    return results[0].verdict


def test_supported_claim_has_explanation_and_evidence():
    result = check_answer("The library opens at 9 AM on weekdays.", "The library opens at 9 AM on weekdays.")[0]
    assert result.verdict is Verdict.SUPPORTED
    assert result.explanation
    assert result.evidence


def test_unsupported_claim():
    assert verdict("The library opens at 9 AM on weekdays.", "The library offers free parking.") is Verdict.NOT_SUPPORTED


def test_partially_supported_compound_claim():
    result = check_answer(
        "Requests take 7 business days.",
        "Requests take 7 business days, but approvals are automatic.",
    )[0]
    assert result.verdict is Verdict.PARTIALLY_SUPPORTED
    assert result.explanation


def test_contradictory_duration_is_not_supported():
    result = check_answer(
        "Requests take 7 business days.",
        "Requests take 5 days.",
    )[0]
    assert result.verdict is Verdict.NOT_SUPPORTED
    assert "duration" in result.explanation or "quantity" in result.explanation


def test_contradictory_date_is_not_supported():
    assert verdict("The event is on March 12, 2025.", "The event is on March 13, 2025.") is Verdict.NOT_SUPPORTED


def test_contradictory_bare_number_is_not_supported():
    result = check_answer("The project has 12 reviewers.", "The project has 8 reviewers.")[0]
    assert result.verdict is Verdict.NOT_SUPPORTED
    assert "number" in result.explanation


def test_conflicting_negation_is_not_supported():
    result = check_answer("The service is available on weekends.", "The service is not available on weekends.")[0]
    assert result.verdict is Verdict.NOT_SUPPORTED
    assert "polarity" in result.explanation


def test_empty_answer_has_no_claims():
    assert check_answer("Any reference.", " \n ") == []


def test_empty_reference_does_not_support_a_claim():
    result = check_answer("", "The library opens at 9 AM.")[0]
    assert result.verdict is Verdict.NOT_SUPPORTED
    assert result.explanation


def test_claim_splitting_handles_sentences_semicolons_and_newlines():
    assert split_claims("First claim. Second claim; third claim\nFourth claim") == [
        "First claim.", "Second claim", "third claim", "Fourth claim"
    ]


def test_compound_sentence_stays_one_reported_claim():
    results = check_answer("The town is on the coast.", "The town is on the coast, and it has three airports.")
    assert len(results) == 1
    assert results[0].verdict is Verdict.PARTIALLY_SUPPORTED
