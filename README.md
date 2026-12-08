# Grounded or Not

A small, dependency-free Python project that checks claims in an AI-generated answer against a reference text. It uses deterministic text rules; there are no paid APIs or external AI services.

## Requirements

- Python 3.10 or newer
- `pytest` to run the test suite (already available in the supplied virtual environment)

The application itself uses only the Python standard library.

## Run the demo

From the project directory, run:

```powershell
python -m grounded_or_not --demo
```

The demo runs one supported, one unsupported, and one partially supported example from `examples/cases.json`.

## Check your own files

Save the reference and answer as UTF-8 text files, then run:

```powershell
python -m grounded_or_not --reference path\to\reference.txt --answer path\to\answer.txt
```

Each result includes the claim, one of `SUPPORTED`, `NOT_SUPPORTED`, or `PARTIALLY_SUPPORTED`, an explanation, and matching reference sentence(s) when available. Empty answers print `No claims to check.`

## Run tests

```powershell
pytest
```

If the virtual environment is not active, use its executables directly:

```powershell
.\venv\Scripts\python.exe -m grounded_or_not --demo
.\venv\Scripts\pytest.exe
```

## How the checker works

1. The answer is split at sentence punctuation, newlines, and semicolons. Conjunctions stay in the displayed claim, while simple coordinated parts (such as clauses joined by “and” or “but”) are evaluated separately.
2. Each clause is compared with each reference sentence. The checker lowercases text, tokenizes words and numbers, ignores a small fixed list of common words, and calculates the share of claim content tokens that occur in the best matching reference sentence.
3. A clause is `SUPPORTED` at 80% or higher lexical coverage, `PARTIALLY_SUPPORTED` from 35% up to 80%, and `NOT_SUPPORTED` below 35%. A compound claim is supported only if all clauses are supported, unsupported if all are unsupported, and partially supported when the clauses have mixed outcomes.
4. Numeric quantities with common units, dates, and other numbers are also extracted. If the closest matching reference sentence includes a value in the same category and the claim value is absent from it, the clause is marked `NOT_SUPPORTED` even if its wording overlaps. For example, “5 days” conflicts with “7 business days.” A simple negation check also catches polarity reversals such as “available” versus “not available” when the surrounding wording matches.
5. Every verdict includes a plain-language explanation. The best matching reference sentence(s) are included as evidence where the lexical matcher finds any overlap.

## Limitations

This is an intentionally simple, explainable baseline, not a semantic fact checker. It cannot reliably understand paraphrases, pronouns, implication, complex negation scope, or whether words appear in the correct factual relationship. Lexical overlap can overstate support. Number/date checks only recognize common patterns and units. Clause splitting at conjunctions can split phrases such as “research and development.” Review results before relying on them for consequential decisions.

The deterministic rules and thresholds live in `grounded_or_not/checker.py`; no network access, model weights, or third-party runtime packages are used.
