"""Command-line entry point for Grounded or Not."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .checker import check_answer


def _format_results(reference: str, answer: str) -> str:
    results = check_answer(reference, answer)
    if not results:
        return "No claims to check."
    lines: list[str] = []
    for index, result in enumerate(results, 1):
        lines.append(f"{index}. {result.verdict.value}: {result.claim}")
        lines.append(f"   Explanation: {result.explanation}")
        if result.evidence:
            lines.append("   Evidence: " + " | ".join(result.evidence))
    return "\n".join(lines)


def _demo() -> int:
    cases_path = Path(__file__).resolve().parent.parent / "examples" / "cases.json"
    cases = json.loads(cases_path.read_text(encoding="utf-8"))
    print("Grounded or Not - deterministic demo\n")
    for case in cases:
        print(f"Example: {case['name']}")
        print(_format_results(case["reference"], case["answer"]))
        print()
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check answer claims against a reference document.")
    parser.add_argument("--reference", type=Path, help="UTF-8 text file containing the reference")
    parser.add_argument("--answer", type=Path, help="UTF-8 text file containing the answer")
    parser.add_argument("--demo", action="store_true", help="run the three included example cases")
    args = parser.parse_args(argv)
    if args.demo:
        if args.reference or args.answer:
            parser.error("--demo cannot be combined with --reference or --answer")
        return _demo()
    if not args.reference or not args.answer:
        parser.error("provide both --reference and --answer, or use --demo")
    try:
        reference = args.reference.read_text(encoding="utf-8")
        answer = args.answer.read_text(encoding="utf-8")
    except OSError as exc:
        print(f"Error reading input file: {exc}", file=sys.stderr)
        return 2
    print(_format_results(reference, answer))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
