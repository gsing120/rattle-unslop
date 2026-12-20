"""rattle-unslop CLI: scan, score, gate."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from .linter import ALL_RULE_CODES, lint_path, rule_counts

MAX_DISPLAY_FINDINGS = 50


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="rattle-unslop",
        description="Deterministic anti-slop linter under a Rattle contract",
    )
    parser.add_argument("path", nargs="?", default=".")
    parser.add_argument("--json", action="store_true")
    parser.add_argument(
        "--fail-under",
        type=int,
        default=0,
        help="exit 1 if score below this (CI gate)",
    )
    parser.add_argument(
        "--list-rules",
        action="store_true",
        help="print rule counts by category and exit",
    )
    args = parser.parse_args(argv)
    if args.list_rules:
        counts = rule_counts()
        total = len(ALL_RULE_CODES)
        if args.json:
            print(json.dumps({"total": total, "categories": counts}, indent=2))
        else:
            summary = ", ".join(f"{cat}={cnt}" for cat, cnt in sorted(counts.items()))
            print(f"rattle-unslop: {total} rules ({summary})")
        return 0
    report = lint_path(Path(args.path))
    if args.json:
        print(json.dumps(report.as_dict(), indent=2))
    else:
        print(
            f"rattle-unslop: {report.files_scanned} files, "
            f"score {report.score}/100, verdict {report.verdict}"
        )
        for finding in report.findings[:MAX_DISPLAY_FINDINGS]:
            print(f"  {finding.code} {finding.file}:{finding.line} {finding.message} -> {finding.fix}")
    return 1 if report.score < args.fail_under else 0


if __name__ == "__main__":
    raise SystemExit(main())
