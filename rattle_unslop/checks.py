"""Deterministic structural checks for code and design slop."""

from __future__ import annotations

import re
from dataclasses import dataclass

from .rules import category_applies

MAX_FUNCTION_LINES = 60
MAX_NESTING_DEPTH = 4
ROUNDED_OVERUSE_THRESHOLD = 3
MIN_IDENTICAL_CARDS = 3
ALLOWED_NUMERIC_LITERALS: frozenset[str] = frozenset({"0", "1", "2", "0.0", "1.0", "2.0"})

_PYTHON_SUFFIXES: frozenset[str] = frozenset({".py"})
_BRACE_SUFFIXES: frozenset[str] = frozenset({
    ".js", ".ts", ".tsx", ".jsx", ".rs", ".go", ".java", ".php", ".rt",
})

_STRING_RE = re.compile(r"""(?:r|b|f|u|fr|rf|br|rb)?(?:"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|`(?:\\.|[^`\\])*`)""")
_BLOCK_COMMENT_INLINE_RE = re.compile(r"/\*.*?\*/")
_NUMBER_RE = re.compile(r"(?<![A-Za-z0-9_.])(\d+(?:\.\d+)?)(?![A-Za-z0-9_.])")
_CONST_LINE_RE = re.compile(
    r"^\s*(?:export\s+)?(?:(?:pub\s+)?(?:const|static|final|readonly|val|let)\s+)?"
    r"[A-Z][A-Z0-9_]+(?:\s*:\s*[^=]+)?\s*=\s*-?\d+(?:\.\d+)?\s*;?\s*$"
)
_PY_DEF_RE = re.compile(r"^(\s*)(?:async\s+)?def\s+([A-Za-z_]\w*)\s*\(")
_PY_NEW_BLOCK_RE = re.compile(r"^(\s*)(?:if|for|async\s+for|while|try|with|async\s+with|match)\b")
_PY_CONT_BLOCK_RE = re.compile(r"^(\s*)(?:elif|else|except|finally|case)\b")
_BRACE_FUNC_RE = re.compile(
    r"^\s*(?:(?:export\s+)?(?:default\s+)?(?:pub(?:\([^)]*\))?\s+)?(?:async\s+)?(?:function|fn|func)\b"
    r"|(?:export\s+)?(?:const|let|var)\s+[A-Za-z_]\w*\s*=\s*(?:async\s+)?\([^)]*\)\s*(?::[^=]+)?=>\s*\{)"
)
_BRACE_CONTROL_RE = re.compile(
    r"\b(?:if|else\s+if|else|for|while|do|try|catch|finally|switch|match)\b[^{;\n]*\{"
)

_CENTER_RE = re.compile(r"\btext-center\b|text-align\s*:\s*center", re.IGNORECASE)
_HERO_RE = re.compile(r"<h1\b|class(?:Name)?=[\"'][^\"']*hero|\btext-(?:4xl|5xl|6xl|7xl)\b|\.hero\b", re.IGNORECASE)
_THREE_GRID_RE = re.compile(
    r"\b(?:sm:|md:|lg:|xl:)?grid-cols-3\b|grid-template-columns\s*:\s*repeat\(\s*3\s*,",
    re.IGNORECASE,
)
_CARD_CLASS_RE = re.compile(r"class(?:Name)?=[\"'][^\"']*\bcard\b", re.IGNORECASE)
_UNIVERSAL_ROUNDED_RE = re.compile(r"\*[^{]*\{[^}]*border-radius\s*:", re.IGNORECASE | re.DOTALL)
_LARGE_ROUNDED_RE = re.compile(
    r"\brounded-(?:xl|2xl|3xl|full)\b"
    r"|border-radius\s*:\s*(?:(?:1[2-9]|[2-9]\d|\d{3,})px|[1-9]\d*(?:\.\d+)?rem|50%)",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class RawFinding:
    code: str
    category: str
    line: int
    message: str
    fix: str


def _is_ignored(line: str) -> bool:
    return '"US' in line or "unslop-ignore" in line


def _strip_code_line(line: str, in_block_comment: bool) -> tuple[str, bool]:
    cleaned = line
    if in_block_comment:
        end = cleaned.find("*/")
        if end == -1:
            return "", True
        cleaned = cleaned[end + 2 :]
        in_block_comment = False
    cleaned = _BLOCK_COMMENT_INLINE_RE.sub("", cleaned)
    start = cleaned.find("/*")
    if start != -1:
        cleaned = cleaned[:start]
        in_block_comment = True
    cleaned = _STRING_RE.sub('""', cleaned)
    for marker in ("//", "#"):
        idx = cleaned.find(marker)
        if idx != -1:
            cleaned = cleaned[:idx]
    return cleaned, in_block_comment


def _clean_code_lines(lines: list[str]) -> list[str]:
    cleaned_lines: list[str] = []
    in_triple: str | None = None
    in_block_comment = False
    for raw in lines:
        if in_triple is not None:
            if in_triple in raw:
                in_triple = None
            cleaned_lines.append("")
            continue
        stripped = raw.lstrip()
        triple = _opening_triple_quote(stripped)
        if triple is not None:
            if stripped.count(triple) < 2:
                in_triple = triple
            cleaned_lines.append("")
            continue
        cleaned, in_block_comment = _strip_code_line(raw, in_block_comment)
        cleaned_lines.append(cleaned)
    return cleaned_lines


def _opening_triple_quote(stripped: str) -> str | None:
    for quote in ('"""', "'''"):
        if stripped.startswith((quote, f"r{quote}", f"f{quote}", f"b{quote}")):
            return quote
    return None


def _is_python_mode(suffix: str, text: str) -> bool:
    if suffix in _PYTHON_SUFFIXES:
        return True
    if suffix in _BRACE_SUFFIXES:
        return False
    return bool(_PY_DEF_RE.search(text) or re.search(r"^\s*(?:if|for|while|try|with)\b.*:\s*$", text, re.MULTILINE))


def _is_brace_mode(suffix: str, text: str) -> bool:
    if suffix in _BRACE_SUFFIXES:
        return True
    if suffix in _PYTHON_SUFFIXES:
        return False
    return "{" in text and "}" in text


def _check_magic_numbers(lines: list[str], cleaned: list[str]) -> list[RawFinding]:
    findings: list[RawFinding] = []
    for idx, (raw, code) in enumerate(zip(lines, cleaned), start=1):
        if _is_ignored(raw) or not code.strip() or _CONST_LINE_RE.match(code):
            continue
        for match in _NUMBER_RE.finditer(code):
            literal = match.group(1)
            if literal in ALLOWED_NUMERIC_LITERALS:
                continue
            findings.append(RawFinding(
                code="US112",
                category="code",
                line=idx,
                message=f"Magic number in code: {literal}",
                fix="Extract the literal into a named constant that states its unit or meaning.",
            ))
            break
    return findings


def _check_python_god_functions(lines: list[str], cleaned: list[str]) -> list[RawFinding]:
    findings: list[RawFinding] = []
    total = len(lines)
    for idx, (raw, code) in enumerate(zip(lines, cleaned)):
        match = _PY_DEF_RE.match(code)
        if not match or _is_ignored(raw):
            continue
        def_indent = len(match.group(1).expandtabs())
        end_idx = _python_block_end(cleaned, idx, def_indent, total)
        length = end_idx - idx + 1
        if length > MAX_FUNCTION_LINES:
            findings.append(RawFinding(
                code="US113",
                category="code",
                line=idx + 1,
                message=f"God function ({length} lines exceeds {MAX_FUNCTION_LINES})",
                fix="Split into smaller single-purpose functions with clear contracts.",
            ))
    return findings


def _python_block_end(cleaned: list[str], start_idx: int, def_indent: int, total: int) -> int:
    last_body = start_idx
    for pos in range(start_idx + 1, total):
        line = cleaned[pos]
        if not line.strip():
            continue
        indent = len(line.expandtabs()) - len(line.expandtabs().lstrip())
        if indent <= def_indent:
            break
        last_body = pos
    return last_body


def _check_brace_god_functions(lines: list[str], cleaned: list[str]) -> list[RawFinding]:
    findings: list[RawFinding] = []
    total = len(lines)
    for idx, (raw, code) in enumerate(zip(lines, cleaned)):
        if not _BRACE_FUNC_RE.match(code) or _is_ignored(raw):
            continue
        end_idx = _brace_block_end(cleaned, idx, total)
        if end_idx is None:
            continue
        length = end_idx - idx + 1
        if length > MAX_FUNCTION_LINES:
            findings.append(RawFinding(
                code="US113",
                category="code",
                line=idx + 1,
                message=f"God function ({length} lines exceeds {MAX_FUNCTION_LINES})",
                fix="Split into smaller single-purpose functions with clear contracts.",
            ))
    return findings


def _brace_block_end(cleaned: list[str], start_idx: int, total: int) -> int | None:
    depth = 0
    opened = False
    for pos in range(start_idx, total):
        for ch in cleaned[pos]:
            if ch == "{":
                depth += 1
                opened = True
            elif ch == "}" and opened:
                depth -= 1
            if opened and depth == 0:
                return pos
    return None


def _check_python_nesting(lines: list[str], cleaned: list[str]) -> list[RawFinding]:
    findings: list[RawFinding] = []
    stack: list[int] = []
    prev_depth = 0
    for idx, (raw, code) in enumerate(zip(lines, cleaned), start=1):
        if not code.strip():
            continue
        indent = len(code.expandtabs()) - len(code.expandtabs().lstrip())
        while stack and indent <= stack[-1]:
            stack.pop()
        if _PY_NEW_BLOCK_RE.match(code):
            stack.append(indent)
        elif _PY_CONT_BLOCK_RE.match(code):
            stack.append(indent)
        depth = len(stack)
        if depth >= MAX_NESTING_DEPTH and prev_depth < MAX_NESTING_DEPTH and not _is_ignored(raw):
            findings.append(RawFinding(
                code="US114",
                category="code",
                line=idx,
                message=f"Deep control-flow nesting (depth {depth}, max {MAX_NESTING_DEPTH - 1})",
                fix="Flatten with early returns (guard clauses) or extract a helper function.",
            ))
        prev_depth = depth
    return findings


def _check_brace_nesting(lines: list[str], cleaned: list[str]) -> list[RawFinding]:
    findings: list[RawFinding] = []
    stack: list[bool] = []
    control_depth = 0
    for idx, (raw, code) in enumerate(zip(lines, cleaned), start=1):
        if not code.strip():
            continue
        control_opens = len(_BRACE_CONTROL_RE.findall(code))
        prev_depth = control_depth
        control_depth = _advance_brace_stack(stack, code, control_opens, control_depth)
        if control_depth >= MAX_NESTING_DEPTH and prev_depth < MAX_NESTING_DEPTH and not _is_ignored(raw):
            findings.append(RawFinding(
                code="US114",
                category="code",
                line=idx,
                message=f"Deep control-flow nesting (depth {control_depth}, max {MAX_NESTING_DEPTH - 1})",
                fix="Flatten with early returns (guard clauses) or extract a helper function.",
            ))
    return findings


def _advance_brace_stack(
    stack: list[bool],
    code: str,
    control_opens: int,
    control_depth: int,
) -> int:
    remaining = control_opens
    for ch in code:
        if ch == "{":
            is_control = remaining > 0
            if is_control:
                remaining -= 1
                control_depth += 1
            stack.append(is_control)
        elif ch == "}" and stack:
            if stack.pop():
                control_depth -= 1
    return control_depth


def _check_centered_hero_three_cards(text: str, lines: list[str]) -> list[RawFinding]:
    if not (_CENTER_RE.search(text) and _HERO_RE.search(text)):
        return []
    grid_match = _THREE_GRID_RE.search(text)
    if grid_match:
        line_no = text.count("\n", 0, grid_match.start()) + 1
    else:
        cards = list(_CARD_CLASS_RE.finditer(text))
        if len(cards) < MIN_IDENTICAL_CARDS:
            return []
        line_no = text.count("\n", 0, cards[0].start()) + 1
    source_line = lines[line_no - 1] if 0 < line_no <= len(lines) else ""
    if _is_ignored(source_line):
        return []
    return [RawFinding(
        code="US302",
        category="design",
        line=line_no,
        message="Cookie-cutter centered hero plus 3-card grid layout",
        fix="Structure the page around real content hierarchy instead of a centered hero over three identical cards.",
    )]


def _check_rounded_everything(text: str, lines: list[str]) -> list[RawFinding]:
    uni = _UNIVERSAL_ROUNDED_RE.search(text)
    if uni:
        line_no = text.count("\n", 0, uni.start()) + 1
        source_line = lines[line_no - 1] if 0 < line_no <= len(lines) else ""
        if not _is_ignored(source_line):
            return [RawFinding(
                code="US306",
                category="design",
                line=line_no,
                message="Universal border-radius applied to every element",
                fix="Restrict large radii to a deliberate radius scale; keep structural containers sharp or subtle.",
            )]
    hits: list[int] = []
    for match in _LARGE_ROUNDED_RE.finditer(text):
        line_no = text.count("\n", 0, match.start()) + 1
        source_line = lines[line_no - 1] if 0 < line_no <= len(lines) else ""
        if not _is_ignored(source_line):
            hits.append(line_no)
    if len(hits) < ROUNDED_OVERUSE_THRESHOLD:
        return []
    return [RawFinding(
        code="US306",
        category="design",
        line=hits[ROUNDED_OVERUSE_THRESHOLD - 1],
        message=f"Rounded-everything radius overuse ({len(hits)} large radii)",
        fix="Restrict large radii to a deliberate radius scale; keep structural containers and controls sharp or subtle.",
    )]


def run_structural_checks(text: str, suffix: str) -> list[RawFinding]:
    lines = text.splitlines()
    findings: list[RawFinding] = []
    if category_applies("code", suffix):
        cleaned = _clean_code_lines(lines)
        findings.extend(_check_magic_numbers(lines, cleaned))
        if _is_python_mode(suffix, text):
            findings.extend(_check_python_god_functions(lines, cleaned))
            findings.extend(_check_python_nesting(lines, cleaned))
        if _is_brace_mode(suffix, text):
            findings.extend(_check_brace_god_functions(lines, cleaned))
            findings.extend(_check_brace_nesting(lines, cleaned))
    if category_applies("design", suffix):
        findings.extend(_check_centered_hero_three_cards(text, lines))
        findings.extend(_check_rounded_everything(text, lines))
    return findings
