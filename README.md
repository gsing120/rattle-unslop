# rattle-unslop

Anti-slop tools are blowing up: taste-skill, impeccable, hallmark, unslop.
Most are prompt skills. This is the Rattle version: a deterministic linter
for code, prose, and UI copy where every rule is a check with a root-cause
fix message, scored 0-100, gated in CI, under a contract.

No LLM. No network. Same input, same verdict, every run.

```bash
rattle-unslop . --fail-under 90     # CI gate
rattle-unslop README.md --json
```

Rules US001-US015 prose AI tells, US101-US108 code slop (silent except,
shipped TODO, setTimeout(0), useEffect, workaround comments),
US201-US205 UI copy tells.

Part of the Rattle ecosystem: github.com/gsing120/rattle-kit,
github.com/gsing120/software-factory. Contract: contracts/rattle-unslop.md.
The .rt verdict core is not yet compiled by the research-preview toolchain.
