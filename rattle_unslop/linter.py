"""Deterministic slop detection for code, prose, UI copy, and UI design.

Every rule is a deterministic check with a root-cause fix message, scored
0-100, gated in CI, under a Rattle contract. No LLM, no network, same
input produces the same verdict every run.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .checks import run_structural_checks
from .rules import (
    ALL_RULE_CODES,
    REGEX_RULES,
    TEXT_SUFFIXES,
    category_applies,
    rule_counts,
)

MAX_SCORE = 100
PENALTY_PER_FINDING = 4
CLEAN_SCORE_THRESHOLD = 90
SLOPPY_SCORE_THRESHOLD = 60

_IGNORED_DIRS: frozenset[str] = frozenset({
    ".git",
    "node_modules",
    "__pycache__",
    "tests",
    ".venv",
    "venv",
    "dist",
    "build",
    ".pytest_cache",
})


@dataclass
class Finding:
    code: str
    category: str
    file: str
    line: int
    message: str
    fix: str

    def as_dict(self) -> dict[str, Any]:
        return {
            "code": self.code,
            "category": self.category,
            "file": self.file,
            "line": self.line,
            "message": self.message,
            "fix": self.fix,
        }


@dataclass
class Report:
    files_scanned: int = 0
    findings: list[Finding] = field(default_factory=list)

    @property
    def score(self) -> int:
        return max(0, MAX_SCORE - PENALTY_PER_FINDING * len(self.findings))

    @property
    def verdict(self) -> str:
        if self.score >= CLEAN_SCORE_THRESHOLD:
            return "clean"
        if self.score >= SLOPPY_SCORE_THRESHOLD:
            return "sloppy"
        return "slop"

    def as_dict(self) -> dict[str, Any]:
        return {
            "files_scanned": self.files_scanned,
            "score": self.score,
            "verdict": self.verdict,
            "findings": [f.as_dict() for f in self.findings],
        }


def _is_comment_line(line: str) -> bool:
    stripped = line.lstrip()
    return stripped.startswith(("#", "//", "/*", "*"))


def lint_text(text: str, *, name: str = "<text>") -> list[Finding]:
    findings: list[Finding] = []
    lines = text.splitlines()
    suffix = "" if name.startswith("<") else Path(name).suffix.lower()

    for rule in REGEX_RULES:
        if not category_applies(rule.category, suffix):
            continue
        for match in rule.pattern.finditer(text):
            line = text.count("\n", 0, match.start()) + 1
            source_line = lines[line - 1] if 0 < line <= len(lines) else ""
            if '"US' in source_line or "unslop-ignore" in source_line:
                continue
            if rule.skip_comment_lines and _is_comment_line(source_line):
                continue
            findings.append(Finding(rule.code, rule.category, name, line, rule.message, rule.fix))

    for raw in run_structural_checks(text, suffix):
        findings.append(Finding(raw.code, raw.category, name, raw.line, raw.message, raw.fix))

    findings.sort(key=lambda f: (f.file, f.line, f.code))
    return findings


def _collect_files(path: Path) -> list[Path]:
    if path.is_file():
        return [path]
    return sorted(
        p
        for p in path.rglob("*")
        if p.is_file()
        and p.suffix.lower() in TEXT_SUFFIXES
        and not (_IGNORED_DIRS & set(p.parts))
    )


def lint_path(path: Path) -> Report:
    report = Report()
    for file in _collect_files(Path(path)):
        try:
            text = file.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        report.files_scanned += 1
        report.findings.extend(lint_text(text, name=str(file)))
    return report


__all__ = [
    "ALL_RULE_CODES",
    "Finding",
    "Report",
    "lint_path",
    "lint_text",
    "rule_counts",
]
