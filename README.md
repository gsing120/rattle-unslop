# rattle-unslop

Anti-slop tools are blowing up: taste-skill, impeccable, hallmark, unslop,
stop-slop, no-ai-slop, anti-slop. Most are prompt skills. This is the Rattle
version: a deterministic linter for prose, code, UI copy, and UI design where
every rule is a check with a root-cause fix message, scored 0 to 100, gated
in CI, under a contract.

No LLM. No network. Zero external dependencies. Same input, same verdict, every run.

```bash
rattle-unslop . --fail-under 90     # CI gate
rattle-unslop README.md --json
rattle-unslop --list-rules
```

## Rule table (51 deterministic rules)

| Category | Codes | Count | Scanned files | What it catches |
| --- | --- | ---: | --- | --- |
| Prose | US001-US025 | 25 | All text files | Filler openers, hedge phrases, transition stuffing, em-dash cadence, hype verbs, stock metaphors, inflated adjectives |
| Code | US101-US114 | 14 | Source code (`.py`, `.js`, `.ts`, `.tsx`, `.jsx`, `.rs`, `.go`, `.java`, `.rb`, `.php`, `.rt`) | Silent `except`/`catch`, shipped TODOs, `setTimeout(0)`, `useEffect`, debug logs, workaround comments, `any` escapes, `@ts-ignore`, `eslint-disable`, magic numbers, god functions (>60 lines), deep nesting (>=4 levels) |
| UI copy | US201-US205 | 5 | All text files | Generic CTAs, welcome-to heroes, hype claims, decorative emojis |
| Design / UI | US301-US307 | 7 | `.html`, `.htm`, `.css`, `.tsx`, `.jsx` | Purple-blue gradient defaults, centered hero + 3 identical cards, Inter-only typography, pill eyebrow badges, generic drop shadows, rounded-everything overuse, stock illustration references |
| **Total** | **US001-US307** | **51** | | |

## Agent skill pack

An agent skill pack is included in `SKILL.md` so coding agents can invoke
`rattle-unslop`, interpret JSON or text output, and fix root causes until the
CI gate passes.

## Ecosystem and contract

Part of the Rattle ecosystem: github.com/gsing120/rattle-kit,
github.com/gsing120/software-factory. Contract: contracts/rattle-unslop.md.
The `.rt` verdict core is not yet compiled by the research-preview toolchain.
