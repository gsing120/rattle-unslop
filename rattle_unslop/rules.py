"""Rule catalog and regex-based deterministic checks for rattle-unslop."""

from __future__ import annotations

import re
from dataclasses import dataclass

TEXT_SUFFIXES: frozenset[str] = frozenset({
    ".py", ".js", ".ts", ".tsx", ".jsx", ".md", ".txt", ".html", ".htm",
    ".css", ".rs", ".go", ".java", ".rb", ".php", ".rt",
})

CODE_SUFFIXES: frozenset[str] = frozenset({
    ".py", ".js", ".ts", ".tsx", ".jsx", ".rs", ".go", ".java", ".rb", ".php", ".rt",
})

DESIGN_SUFFIXES: frozenset[str] = frozenset({
    ".html", ".htm", ".css", ".tsx", ".jsx",
})

CATEGORY_SUFFIXES: dict[str, frozenset[str]] = {
    "prose": TEXT_SUFFIXES,
    "ui": TEXT_SUFFIXES,
    "code": CODE_SUFFIXES,
    "design": DESIGN_SUFFIXES,
}


@dataclass(frozen=True)
class RegexRule:
    code: str
    category: str
    pattern: re.Pattern[str]
    message: str
    fix: str
    skip_comment_lines: bool = False


def _compile(
    code: str,
    category: str,
    pattern: str,
    message: str,
    fix: str,
    *,
    flags: int = re.IGNORECASE | re.MULTILINE,
    skip_comment_lines: bool = False,
) -> RegexRule:
    return RegexRule(
        code=code,
        category=category,
        pattern=re.compile(pattern, flags),
        message=message,
        fix=fix,
        skip_comment_lines=skip_comment_lines,
    )


REGEX_RULES: tuple[RegexRule, ...] = (
    # Prose AI tells (US001-US025)
    _compile("US001", "prose", r"\bdelve\b", "AI-tell word: delve", "Say dig, look, or nothing."),
    _compile("US002", "prose", r"\bin today's (fast-paced|digital|modern) world\b", "Filler opener", "Start with the claim."),
    _compile("US003", "prose", r"\b(it's|it is) important to note\b", "Hedge filler", "Just state it."),
    _compile("US004", "prose", r"\bfurthermore\b|\bmoreover\b", "Transition stuffing", "Cut it or use and/but."),
    _compile("US005", "prose", r"\bleverag(e|ing)\b", "Corporate verb", "Say use."),
    _compile("US006", "prose", r"\bseamless(ly)?\b", "Empty adjective", "Name what actually works."),
    _compile("US007", "prose", r"\bcutting-edge\b|\bstate-of-the-art\b", "Empty superlative", "Give the number instead."),
    _compile("US008", "prose", r"\bgame-changer\b|\brevolutioniz", "Hype word", "Show the before/after."),
    _compile("US009", "prose", r"\bunlock (the|your)\b", "Unlock cliche", "Say what it does."),
    _compile("US010", "prose", r"\belevate your\b", "Elevate cliche", "Say the concrete gain."),
    _compile("US011", "prose", r"—", "Em dash (AI cadence tell)", "Use a period or comma."),
    _compile("US012", "prose", r"\bnot only\b.{0,60}\bbut also\b", "Not-only-but-also frame", "Pick the stronger half."),
    _compile("US013", "prose", r"\bin conclusion\b|\bto summarize\b", "School-essay closer", "End on the last real point."),
    _compile("US014", "prose", r"\bwhether you're a\b", "Whether-you're frame", "Name one reader."),
    _compile("US015", "prose", r"\brobust\b", "Vague strength claim", "Bound it: handles what, how much."),
    _compile("US016", "prose", r"\btapestry\b", "AI-tell metaphor: tapestry", "Name the actual parts and how they connect."),
    _compile(
        "US017",
        "prose",
        r"\b(?:(?:digital|evolving|ever-changing|changing|shifting|competitive|modern|tech|technology|business|industry|regulatory|threat|ai|software|security|media|startup|market)\s+landscape|landscape\s+of)\b",
        "Landscape metaphor cliche",
        "Name the market, domain, or set of tools directly.",
    ),
    _compile("US018", "prose", r"\bcrucial\b", "Inflated importance word: crucial", "State what breaks if it is missing."),
    _compile("US019", "prose", r"\bpivotal\b", "Inflated importance word: pivotal", "State what changed because of it."),
    _compile("US020", "prose", r"\bfoster(s|ed|ing)?\b", "AI-tell verb: foster", "Use a concrete verb like build, grow, or enable."),
    _compile("US021", "prose", r"\bshowcas(e|es|ed|ing)\b", "AI-tell verb: showcase", "Say show, display, or demonstrate."),
    _compile("US022", "prose", r"\bunderscor(e|es|ed|ing)\b", "AI-tell verb: underscore", "Say prove, confirm, or point to evidence."),
    _compile("US023", "prose", r"\bvibrant\b", "Generic praise adjective: vibrant", "Give a specific detail instead of a stock adjective."),
    _compile("US024", "prose", r"\bnestled\b", "AI-tell phrasing: nestled", "State the plain location (in, next to, inside)."),
    _compile("US025", "prose", r"\bboast(s|ed|ing)?\b", "Brochure verb: boasts", "Say has, includes, or state the measured spec."),
    # Code slop regex rules (US101-US111; US112-US114 are structural checks)
    _compile("US101", "code", r"except\s+Exception\s*:\s*\n\s*pass\b", "Silent except/pass", "Handle it or let it fail loudly. Fix the real problem."),
    _compile("US102", "code", r"#\s*(TODO|FIXME|XXX)\b", "TODO shipped in code", "Do it now or file an issue and link it."),
    _compile("US103", "code", r"setTimeout\s*\([^,]+,\s*0\s*\)", "setTimeout(0) race patch", "Fix the ordering, do not defer around it."),
    _compile("US104", "code", r"\buseEffect\s*\(", "useEffect (nuance trap)", "Derive state or use the framework API; effects are banned in product code."),
    _compile("US105", "code", r"console\.log\(", "Debug log shipped", "Remove it or use real logging."),
    _compile("US106", "code", r"#.*\b(workaround|hack|temporary fix|for now)\b", "Workaround comment", "Don't justify the workaround. Fix the real problem instead."),
    _compile("US107", "code", r"\bpass\s*#\s*implement", "Stub pretending to be done", "Implement it or raise NotImplementedError."),
    _compile("US108", "code", r"catch\s*\(\s*\w*\s*\)\s*\{\s*\}", "Empty catch", "Handle or rethrow. Silence hides bugs."),
    _compile(
        "US109",
        "code",
        r"(?::\s*any\b|\bas\s+any\b|[<,]\s*any\s*>|\bany\s*\[\s*\])",
        "any-type escape hatch",
        "Define a concrete type, union, or unknown with narrowing instead of any.",
        flags=re.MULTILINE,
        skip_comment_lines=True,
    ),
    _compile("US110", "code", r"@ts-(?:ignore|nocheck)\b", "TypeScript check suppressed with @ts-ignore/@ts-nocheck", "Fix the underlying type mismatch instead of silencing the compiler."),
    _compile("US111", "code", r"\beslint-disable(?:-next-line|-line)?\b", "Linter suppressed with eslint-disable", "Fix the lint violation at the source instead of disabling the rule."),
    # UI copy tells (US201-US205)
    _compile("US201", "ui", r"\bGet Started\b", "Generic CTA", "Name the action: Start building, See prices."),
    _compile("US202", "ui", r"\bWelcome to\b", "Welcome-to hero", "Lead with what it does for them."),
    _compile("US203", "ui", r"\bSupercharge\b|\bTurbocharge\b", "Supercharge cliche", "Give the measured gain."),
    _compile("US204", "ui", r"\bAll-in-one\b", "All-in-one claim", "List the three things it replaces."),
    _compile("US205", "ui", r"✨|🚀|💡", "Emoji-as-decoration", "Use a real icon or nothing."),
    # Design/UI regex rules (US301, US303-US305, US307; US302 & US306 are structural checks)
    _compile(
        "US301",
        "design",
        (
            r"(?:from-(?:purple|indigo|violet)-\d+[^\n\"']{0,80}to-(?:blue|indigo|purple|violet|cyan|sky|fuchsia|pink)-\d+"
            r"|from-blue-\d+[^\n\"']{0,80}to-(?:purple|indigo|violet)-\d+"
            r"|(?:linear|radial)-gradient\([^\)\n]{0,160}(?:purple|indigo|violet|blueviolet|rebeccapurple|#6366f1|#4f46e5|#7c3aed|#8b5cf6|#a855f7|#9333ea|#6d28d9|#667eea|#764ba2)[^\)\n]{0,160}(?:blue|cyan|indigo|purple|violet|#3b82f6|#2563eb|#1d4ed8|#06b6d4|#60a5fa|#4f46e5|#6366f1|#764ba2)[^\)\n]*\)"
            r"|(?:linear|radial)-gradient\([^\)\n]{0,160}(?:blue|#3b82f6|#2563eb|#1d4ed8|#60a5fa)[^\)\n]{0,160}(?:purple|indigo|violet|blueviolet|#6366f1|#4f46e5|#7c3aed|#8b5cf6|#a855f7|#9333ea|#764ba2)[^\)\n]*\))"
        ),
        "Default purple-blue AI gradient",
        "Pick a deliberate brand palette and surface contrast instead of the default purple-blue gradient.",
    ),
    _compile(
        "US303",
        "design",
        (
            r"(?:font-family\s*:\s*['\"]?Inter['\"]?\s*(?:,\s*(?:sans-serif|system-ui|-apple-system|BlinkMacSystemFont|['\"]?Segoe UI['\"]?|Roboto|Helvetica|Arial)\s*)*(?:[;}]|$)"
            r"|fonts\.googleapis\.com/css2?\?(?:(?!family=)[^\"'\s])*family=Inter(?::[^&\"'\s]*)?(?:&(?:(?!family=)[^\"'\s])*)?(?:[\"'&\s)]|$)"
            r"|import\s*\{\s*Inter\s*\}\s*from\s*['\"]next/font/google['\"]"
            r"|font-\[['\"]?Inter['\"]?\])"
        ),
        "Inter-only default typography",
        "Pair an intentional display or editorial typeface with a body font instead of defaulting to Inter alone.",
    ),
    _compile(
        "US304",
        "design",
        (
            r"(?:rounded-full[^\n>]{0,120}(?:text-xs|uppercase|tracking-wid|eyebrow|badge|pill)"
            r"|(?:text-xs|uppercase|tracking-wid|eyebrow|badge|pill)[^\n>]{0,120}rounded-full"
            r"|\.(?:eyebrow|pill|badge)[^{]{0,60}\{[^}]{0,200}border-radius\s*:\s*(?:9999px|999px|50px|100px|99rem))"
        ),
        "Generic pill eyebrow badge",
        "Cut decorative pill badges above headings; let the headline carry the message directly.",
    ),
    _compile(
        "US305",
        "design",
        (
            r"(?:\bshadow-(?:lg|xl|2xl)\b"
            r"|box-shadow\s*:\s*0\s+(?:4px|8px|10px|12px|16px|20px|25px)\s+(?:6px|12px|15px|20px|24px|25px|30px|50px))"
        ),
        "Generic floating drop shadow",
        "Use crisp 1px borders, tonal surface shifts, or a calibrated elevation scale instead of default drop shadows.",
    ),
    _compile(
        "US307",
        "design",
        (
            r"(?:(?:https?://)?(?:www\.)?(?:undraw\.co|storyset\.com|humaaans\.com|openpeeps\.com|blush\.design|drawkit\.(?:io|com)|iradesign\.io|freepik\.com|illustrations\.co|manypixels\.co|ouch\.pics|via\.placeholder\.com|placehold\.co|picsum\.photos|source\.unsplash\.com)"
            r"|\bundraw[-_][a-z0-9_-]+\.(?:svg|png|webp))"
        ),
        "Stock illustration or placeholder image reference",
        "Replace generic stock illustrations with real product screenshots, diagrams, or custom art.",
    ),
)

STRUCTURAL_RULE_META: tuple[tuple[str, str, str], ...] = (
    ("US112", "code", "Magic number literal in logic"),
    ("US113", "code", "God function exceeding line limit"),
    ("US114", "code", "Deep control-flow nesting"),
    ("US302", "design", "Centered hero plus 3-card grid layout"),
    ("US306", "design", "Rounded-everything radius overuse"),
)

ALL_RULE_CODES: tuple[tuple[str, str], ...] = tuple(
    sorted(
        [(r.code, r.category) for r in REGEX_RULES]
        + [(code, cat) for code, cat, _ in STRUCTURAL_RULE_META],
        key=lambda item: item[0],
    )
)


def rule_counts() -> dict[str, int]:
    counts: dict[str, int] = {}
    for _, category in ALL_RULE_CODES:
        counts[category] = counts.get(category, 0) + 1
    return counts


def category_applies(category: str, suffix: str) -> bool:
    if not suffix:
        return True
    allowed = CATEGORY_SUFFIXES.get(category, TEXT_SUFFIXES)
    return suffix.lower() in allowed
