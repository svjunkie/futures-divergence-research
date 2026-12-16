# 0006: Reserve 2025-09-01 onward as an untouched out-of-sample holdout

## Status

Accepted — 2026-08-21

## Context

The acquired GC/YM `ohlcv-1s` sample (`docs/data.md` Acquisition 001) spans
2024-06-01 through 2026-02-01. CLAUDE.md Section 4.2 warns against
automatically treating the newest observations as development data, and
Section 2.8 lists data snooping and train/test contamination among the
leakage risks the project must guard against. Without an explicit boundary,
it is easy for exploratory work (Steps 7–9 of Section 16) to gradually touch
the entire sample, leaving no untouched period left for genuine confirmation
of a result.

## Decision

Split the acquired sample chronologically:

- **Development period:** 2024-06-01 through 2025-08-31 (~15 months). All
  data validation, feature development, event studies, falsification tests,
  and model iteration (Sections 9–11) happen here.
- **Out-of-sample holdout:** 2025-09-01 through 2026-02-01 (~5 months, ~25%
  of the acquired window). Untouched — not explored, not visualized, not
  used for threshold or parameter selection — until a result from the
  development period is finalized and ready for out-of-sample confirmation
  (CLAUDE.md Section 11, "Out-of-sample replication").

This boundary is also recorded in `configs/research.yaml` so it can be
referenced programmatically, per the authority hierarchy (Section 14:
executable configuration outranks this ADR if they ever diverge).

## Alternatives considered

- **Last 20% (~4 months, ~2025-10-01 onward):** closer to a conventional
  train/test ratio; rejected in favor of a slightly larger, deliberately
  chosen holdout.
- **Decide later, holdout only before Step 8/9 begins:** deferring the
  decision was viable since Step 7 (data validation) doesn't touch signal
  discovery, but locking the boundary now removes any risk of it being
  decided implicitly or too late.

## Consequences

- Any notebook or script performing exploratory analysis, feature tuning, or
  event-study work must filter to `< 2025-09-01` unless it is explicitly
  running a final out-of-sample check.
- The development sample is smaller (~15 of 20 months) — accepted
  deliberately in exchange for a real confirmation sample.
- `EXP-000` (`docs/experiments.md`) predates this ADR and covers the overall
  acquisition window choice, not this internal split; it is not superseded.

## Revisit conditions

Revisit only if the development period proves too short to find anything
worth confirming, or if a genuinely new acquisition extends the sample —
not to "unlock" more development data mid-research.

## References

- CLAUDE.md Section 2.8, Section 4.2, Section 11, Section 14
- `docs/data.md` Acquisition 001
- `configs/research.yaml`
