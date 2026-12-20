"""rattle-unslop CLI: scan, score, gate."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .linter import lint_path, lint_text


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="rattle-unslop",
        description="Deterministic anti-slop linter under a Rattle contract")
    parser.add_argument("path", nargs="?", default=".")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--fail-under", type=int, default=0,
                        help="exit 1 if score below this (CI gate)")
    args = parser.parse_args(argv)
    report = lint_path(Path(args.path))
    if args.json:
        print(json.dumps(report.as_dict(), indent=2))
    else:
        print(f"rattle-unslop: {report.files_scanned} files, "
              f"score {report.score}/100, verdict {report.verdict}")
        for f in report.findings[:50]:
            print(f"  {f.code} {f.file}:{f.line} {f.message} -> {f.fix}")
    return 1 if report.score < args.fail_under else 0


if __name__ == "__main__":
    raise SystemExit(main())
