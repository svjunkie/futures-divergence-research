# 0004: Separate features from trading signals

## Status

Accepted — 2026-08-20

## Context

Features (divergence, RSI, order-flow imbalance, etc.) are information
calculations. Signals combine features into candidate trade events/decisions.
Mixing the two makes it impossible to cleanly test whether an individual
feature adds incremental predictive information (Section 1.2, 10) without
also re-deriving trading-rule logic, and risks silently baking a threshold
decision into what should be a reusable measurement.

## Decision

`src/trading_research/features/` contains pure (or mostly pure) calculations
of information — e.g. `divergence.py` computes \(D_t\), it does not decide
`D_t < -2 → BUY`. `src/trading_research/signals/` combines features into
candidate events (e.g. `gc_mean_reversion.py`), and owns thresholds,
combination logic, and event definitions.

## Alternatives considered

- **Single combined module per idea** (e.g. one `gc_mean_reversion.py` that
  both computes indicators and decides events): faster to write initially, but
  makes it impossible to reuse a feature across signals or test its
  incremental contribution in isolation (the M0..M5 framework in Section 10).

## Consequences

- Every new indicator needs a features-layer function before it can be used in
  a signal, even for a quick one-off test.
- Enables the incremental-information framework (M0 → M5) to add/remove one
  feature at a time without touching signal-combination code.

## Revisit conditions

None anticipated; revisit only if the features/signals boundary itself proves
to be the wrong seam (e.g. if signals never end up reusing features across
more than one signal definition).

## References

- CLAUDE.md Section 1.2, Section 7, Section 10, Section 15
