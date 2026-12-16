# 0005: Require event-study evidence before strategy optimization

## Status

Accepted — 2026-08-20

## Context

The project's core risk is overfitting a backtest to noise (Section 2.1,
2.8). It is easy to jump straight to a parameter search over entries, exits,
stops, and thresholds and produce an impressive-looking but spurious backtest.

## Decision

Follow the ordering in Section 2.1: event studies → conditional return
analysis → controls/falsification tests → simple statistical models →
realistic execution simulation → strategy optimization. No parameter search
over trading-rule thresholds begins until an event study (Section 9) and its
falsification tests (Section 11) have been run and documented.

## Alternatives considered

- **Optimize directly on a backtest with walk-forward validation**: walk-
  forward validation alone does not prevent an initial idea from being
  spurious; it only prevents in-sample overfitting of parameters once an idea
  is already assumed to work.

## Consequences

- Every new hypothesis (docs/hypotheses.md) must have an event-study result
  and at least the baseline falsification tests (random-time control,
  RSI-only, divergence-only) before any threshold/parameter tuning is
  attempted on it.
- Slower path to a "backtest with a P&L number," by design.

## Revisit conditions

None anticipated — this ordering is close to the project's core purpose
(Section 17). Revisit only via explicit, deliberate agreement, not as a
shortcut under time pressure.

## References

- CLAUDE.md Section 2.1, Section 9, Section 11, Section 15, Section 17
