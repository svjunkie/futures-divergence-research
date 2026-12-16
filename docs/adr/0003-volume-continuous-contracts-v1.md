# 0003: Use volume-based continuous futures for V1 exploratory analysis

## Status

Accepted — 2026-08-20

## Context

GC and YM are traded across multiple expiring contracts. Building correct,
economically-sound manual roll logic (volume/open-interest triggers, roll-day
price adjustment method, etc.) is nontrivial and easy to get subtly wrong in
ways that silently corrupt an entire series. The initial goal (Section 1.1) is
to determine whether a predictive effect exists at all, not to build
production-grade execution infrastructure.

## Decision

Use Databento's volume-based continuous contracts (e.g. `GC.v.0`, `YM.v.0`)
for V1 exploratory research. Record the underlying contract mapping for every
observation, inspect roll periods explicitly, and do not assume roll
transitions are economically irrelevant.

## Alternatives considered

- **Manual roll logic from individual expiries**: more control and
  correctness guarantees, but premature — significant implementation effort
  before it's known whether the underlying signal exists at all.
- **Calendar-day continuous contracts**: simpler trigger rule than
  volume-based, but volume-based better reflects actual liquidity migration
  between contracts, which matters for microstructure work later.

## Consequences

- Roll-period behavior must be inspected during data validation (Step 7)
  before trusting signals near roll dates.
- Explicit contract-level handling must be revisited before any
  production-grade execution simulation (Section 4.4).

## Revisit conditions

Revisit before Phase B/C microstructure work if roll-period artifacts turn out
to materially affect results, or before any execution-cost work that needs
contract-level precision.

## References

- CLAUDE.md Section 4.4, Section 15
