# Contract: rattle-unslop

## Requires
- effects: none
- Input is text files; no network, no LLM.

## Ensures
- Same input produces the same findings, score, and verdict every run.
- Every finding carries a code, location, and root-cause fix message.
- Score is bounded 0 to 100; verdict is clean, sloppy, or slop.
- The gate exits nonzero exactly when score is below the threshold.

## Failure modes
- Unreadable files are skipped, never crash the scan.

## Assumptions
- @assumed(review-by: 2027-01-20) .rt verdict core not yet compiled by the research-preview Rattle toolchain.
