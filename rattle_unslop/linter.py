"""Deterministic slop detection for code, prose, and UI copy.

Inspired by the anti-slop wave (unslop, taste-skill, impeccable, hallmark,
stop-slop): those are mostly prompt skills. This is the Rattle version:
every rule is a check with a root-cause fix message, scored, gated in CI,
under a contract. No LLM, no network, same input same verdict.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

# (code, category, pattern, message, fix)
_RULES: list[tuple[str, str, str, str, str]] = [
    # Prose AI tells
    ("US001", "prose", r"\bdelve\b", "AI-tell word: delve", "Say dig, look, or nothing."),
    ("US002", "prose", r"\bin today's (fast-paced|digital|modern) world\b", "Filler opener", "Start with the claim."),
    ("US003", "prose", r"\b(it's|it is) important to note\b", "Hedge filler", "Just state it."),
    ("US004", "prose", r"\bfurthermore\b|\bmoreover\b", "Transition stuffing", "Cut it or use and/but."),
    ("US005", "prose", r"\bleverag(e|ing)\b", "Corporate verb", "Say use."),
    ("US006", "prose", r"\bseamless(ly)?\b", "Empty adjective", "Name what actually works."),
    ("US007", "prose", r"\bcutting-edge\b|\bstate-of-the-art\b", "Empty superlative", "Give the number instead."),
    ("US008", "prose", r"\bgame-changer\b|\brevolutioniz", "Hype word", "Show the before/after."),
    ("US009", "prose", r"\bunlock (the|your)\b", "Unlock cliché", "Say what it does."),
    ("US010", "prose", r"\belevate your\b", "Elevate cliché", "Say the concrete gain."),
    ("US011", "prose", r"—", "Em dash (AI cadence tell)", "Use a period or comma."),
    ("US012", "prose", r"\bnot only\b.{0,60}\bbut also\b", "Not-only-but-also frame", "Pick the stronger half."),
    ("US013", "prose", r"\bin conclusion\b|\bto summarize\b", "School-essay closer", "End on the last real point."),
    ("US014", "prose", r"\bwhether you're a\b", "Whether-you're frame", "Name one reader."),
    ("US015", "prose", r"\brobust\b", "Vague robustness claim", "Bound it: handles what, how much."),
    # Code slop
    ("US101", "code", r"except\s+Exception\s*:\s*\n\s*pass\b", "Silent except/pass", "Handle it or let it fail loudly. Fix the real problem."),
    ("US102", "code", r"#\s*(TODO|FIXME|XXX)\b", "TODO shipped in code", "Do it now or file an issue and link it."),
    ("US103", "code", r"setTimeout\s*\([^,]+,\s*0\s*\)", "setTimeout(0) race patch", "Fix the ordering, do not defer around it."),
    ("US104", "code", r"\buseEffect\s*\(", "useEffect (nuance trap)", "Derive state or use the framework API; effects are banned in product code."),
    ("US105", "code", r"console\.log\(", "Debug log shipped", "Remove it or use real logging."),
    ("US106", "code", r"#.*\b(workaround|hack|temporary fix|for now)\b", "Workaround comment", "Don't justify the workaround. Fix the real problem instead."),
    ("US107", "code", r"\bpass\s*#\s*implement", "Stub pretending to be done", "Implement it or raise NotImplementedError."),
    ("US108", "code", r"catch\s*\(\s*\w*\s*\)\s*\{\s*\}", "Empty catch", "Handle or rethrow. Silence hides bugs."),
    # UI copy tells
    ("US201", "ui", r"\bGet Started\b", "Generic CTA", "Name the action: Start building, See prices."),
    ("US202", "ui", r"\bWelcome to\b", "Welcome-to hero", "Lead with what it does for them."),
    ("US203", "ui", r"\bSupercharge\b|\bTurbocharge\b", "Supercharge cliché", "Give the measured gain."),
    ("US204", "ui", r"\bAll-in-one\b", "All-in-one claim", "List the three things it replaces."),
    ("US205", "ui", r"✨|🚀|💡", "Emoji-as-decoration", "Use a real icon or nothing."),
]

_COMPILED = [(code, cat, re.compile(pat, re.IGNORECASE | re.MULTILINE), msg, fix)
             for code, cat, pat, msg, fix in _RULES]

_TEXT_SUFFIXES = {".py", ".js", ".ts", ".tsx", ".jsx", ".md", ".txt", ".html",
                  ".css", ".rs", ".go", ".java", ".rb", ".php", ".rt"}


@dataclass
class Finding:
    code: str
    category: str
    file: str
    line: int
    message: str
    fix: str

    def as_dict(self) -> dict[str, Any]:
        return {"code": self.code, "category": self.category, "file": self.file,
                "line": self.line, "message": self.message, "fix": self.fix}


@dataclass
class Report:
    files_scanned: int = 0
    findings: list[Finding] = field(default_factory=list)

    @property
    def score(self) -> int:
        return max(0, 100 - 4 * len(self.findings))

    @property
    def verdict(self) -> str:
        if self.score >= 90:
            return "clean"
        if self.score >= 60:
            return "sloppy"
        return "slop"

    def as_dict(self) -> dict[str, Any]:
        return {"files_scanned": self.files_scanned, "score": self.score,
                "verdict": self.verdict,
                "findings": [f.as_dict() for f in self.findings]}


def lint_text(text: str, *, name: str = "<text>") -> list[Finding]:
    findings: list[Finding] = []
    lines = text.splitlines()
    for code, cat, pattern, message, fix in _COMPILED:
        for match in pattern.finditer(text):
            line = text.count("\n", 0, match.start()) + 1
            source_line = lines[line - 1] if 0 < line <= len(lines) else ""
            if '"US' in source_line or "unslop-ignore" in source_line:
                continue
            findings.append(Finding(code, cat, name, line, message, fix))
    findings.sort(key=lambda f: (f.file, f.line, f.code))
    return findings


def lint_path(path: Path) -> Report:
    path = Path(path)
    report = Report()
    files = [path] if path.is_file() else sorted(
        p for p in path.rglob("*")
        if p.is_file() and p.suffix in _TEXT_SUFFIXES
        and ".git" not in p.parts and "node_modules" not in p.parts
        and "__pycache__" not in p.parts and "tests" not in p.parts)
    for file in files:
        try:
            text = file.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        report.files_scanned += 1
        report.findings.extend(lint_text(text, name=str(file)))
    return report
