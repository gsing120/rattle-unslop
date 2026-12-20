---
name: rattle-unslop
description: Run deterministic anti-slop checks on code, prose, UI copy, and HTML/CSS/TSX/JSX design under a Rattle contract, then fix root causes until the score clears the CI gate.
---

# rattle-unslop Skill Pack

Use `rattle-unslop` to audit repositories, docs, source files, and frontend markup with deterministic, zero-dependency checks. Same input produces the same findings, score (0 to 100), and verdict every run. No LLM calls and no network access.

## When to run

- Before opening a PR or releasing docs, landing pages, or UI components.
- After drafting prose, marketing copy, or frontend templates with an AI assistant.
- In CI pipelines to enforce a minimum quality floor (`--fail-under 90`).

## Commands

```bash
# Scan the repository and gate at score >= 90
rattle-unslop . --fail-under 90

# Scan a single file with machine-readable JSON output
rattle-unslop src/LandingPage.tsx --json

# Print deterministic rule counts by category
rattle-unslop --list-rules

# Run directly from source without installing
python3 -m rattle_unslop.cli . --fail-under 90
```

## Scoring and verdicts

- Starts at `100`, subtracting `4` points per finding (floored at `0`).
- `clean`: score `>= 90`
- `sloppy`: score `60` to `89`
- `slop`: score `< 60`
- Exit status is `1` when `score < --fail-under`, otherwise `0`.

## Rule categories (51 rules)

| Category | Codes | Count | Applies to |
| --- | --- | ---: | --- |
| Prose | `US001` to `US025` | 25 | All text files |
| Code | `US101` to `US114` | 14 | Source code (`.py`, `.js`, `.ts`, `.tsx`, `.jsx`, `.rs`, `.go`, `.java`, `.rb`, `.php`, `.rt`) |
| UI copy | `US201` to `US205` | 5 | All text files |
| Design / UI | `US301` to `US307` | 7 | Frontend files (`.html`, `.htm`, `.css`, `.tsx`, `.jsx`) |

## Fixing workflow

1. Run `rattle-unslop . --fail-under 90` (or target the files you changed).
2. Read each finding's code, `file:line`, message, and root-cause fix prompt.
3. Fix the root cause rather than masking symptoms:
   - **Prose (`US001-US025`)**: cut filler openers, hedge phrases, em-dash cadence, inflated adjectives, and stock metaphors. Replace with direct claims, concrete nouns, and measured numbers.
   - **Code (`US101-US114`)**: handle or propagate errors explicitly, ship real logging instead of debug prints, replace `any` with concrete types or narrowed `unknown`, resolve type/lint errors instead of adding compiler suppressions, extract bare numeric literals into named constants, split functions over 60 lines, and flatten deeply nested control flow with guard clauses.
   - **UI copy (`US201-US205`)**: replace generic buttons and headlines with the concrete action and measurable benefit; cut decorative emojis.
   - **Design / UI (`US301-US307`)**: replace default purple-blue gradients, centered hero over three identical cards, Inter-only typography, pill eyebrow badges, heavy generic drop shadows, universal or overused large radii, and stock illustration URLs with deliberate palette, typography pairing, layout hierarchy, and real product visuals.
4. Reserve inline `unslop-ignore` comments strictly for intentional test fixtures or documentation examples that must contain a flagged pattern.
5. Re-run `rattle-unslop . --fail-under 90` and verify exit code `0`.

## Contract

See `contracts/rattle-unslop.md` for preconditions, postconditions, and failure modes.
