# 0007: Scope trailing/forward return windows to a single trading session

## Status

Accepted — 2026-08-21

## Context

`trailing_return`/`forward_return` (`src/trading_research/features/returns.py`)
and `divergence.py`'s cross-series (GC/YM) asof alignment currently use pure
wall-clock-time lookups: for a given timestamp `t` and an offset, they find
the nearest real observation at/after (or at/before) `t ± offset`, with no
regard for what happened between `t` and that observation.

Data validation (`notebooks/01_data_exploration.ipynb`) established that the
GC/YM `ohlcv-1s` data has two structurally different kinds of temporal gap:

- **Ordinary intra-session sparsity** — only ~54% of consecutive rows are
  exactly 1 second apart; the rest reflect normal seconds with no trade.
  This is expected and already handled correctly: the asof design finds the
  nearest real observation rather than assuming fixed cadence, and that
  should not change.
- **Structural gaps** — a daily ~60-minute CME maintenance halt (Mon–Thu
  nights) and a ~49-hour weekly close (Friday afternoon–Sunday evening).
  These represent genuine absence of market activity, not sparse sampling
  of continuous activity.

Separately: the account this research targets is structurally forced to
close all positions at the end of each trading session — it cannot hold a
position across a halt or the weekly close.

A time-denominated window that silently spans a structural gap has two
distinct problems, not one:

1. **Execution feasibility.** `trailing_return`/`forward_return` stand in
   for a hypothetical trade's lookback/holding window. A window spanning a
   halt doesn't correspond to any position the account could actually hold,
   so including it in an event study misrepresents what's tradeable.
2. **Semantic integrity.** "120 seconds" is a specific, claimed quantity.
   If the window silently walks across a 60-minute halt, the function
   returns a value while quietly breaking its own contract about what it
   measures — and blends two different liquidity regimes (continuous
   intraday trading vs. an inactive halt) under one horizon label.

Both problems are specific to *time-bounded, tradeable* windows. They do not
apply uniformly to every feature in the project — see the RSI exemption
below.

## Decision

- Define a **trading session** as the maximal contiguous span of
  observations not separated by a gap exceeding a configured threshold,
  calibrated from the validated gap distribution: comfortably above
  ordinary quiet-second gaps, comfortably below the ~60-minute halt.
- `trailing_return` and `forward_return` (`features/returns.py`) gain an
  optional session-awareness input. When supplied, any window whose
  calendar span would cross a session boundary resolves to **null** rather
  than reaching into an adjacent session for the nearest observation.
  Default behavior (no session input) is unchanged, so existing results
  (EXP-001) remain exactly reproducible against the original function
  contract — session-awareness is opt-in per caller, not a retroactive
  behavior change.
- `divergence.py`'s cross-series (GC/YM) asof alignment gets the same
  treatment: a target timestamp must not be matched to a reference
  observation in a different session.
- **RSI (`momentum.py`) is explicitly exempted** and remains bar/row-based
  and cross-session by design. Rationale: RSI is a state description, not a
  claimed time-bounded return, and it is not itself a tradeable position
  subject to the forced-flat-at-close constraint — nothing about that
  constraint governs what history is legitimate to look at when describing
  the market's current state at a fresh session open. This is a deliberate
  exception, not an oversight; see Alternatives below.
- Future window-based feature/event-study work is expected to pass session
  information through for any calculation representing a claimed holding
  period. RSI is the one documented, permanent exception to this rule.

## Alternatives considered

- **Flag gap-spanning windows and report them as a separate stratum
  instead of excluding them** (the initial proposal, before the account's
  forced-flat constraint was raised as the deciding factor): preserves
  information about what happens across a halt, but doesn't match the
  account's actual constraint and adds a second reported stratum for a case
  the account could never trade in the first place.
- **Exclude only weekly-close-spanning windows, permit daily-halt-spanning
  ones** (on the theory that 60 minutes is less severe than 49 hours):
  rejected — the forced-flat-at-close constraint applies at every session
  boundary, not only weekly ones, and "is this an achievable trade" doesn't
  scale with gap size.
- **Apply the same session constraint to RSI**: considered and rejected.
  The two rationales behind the return-window constraint (execution
  feasibility, semantic integrity of a claimed time span) don't transfer to
  a bar-based state indicator that never claimed a time-denominated meaning
  and isn't itself a position. The one accepted cost: the single `diff()`
  at the first post-halt bar reflects a real price change across the gap,
  and because Wilder's smoothing is an EMA, its influence decays gradually
  into the next several session-open RSI readings rather than being
  quarantined to one bar. This is treated as real information (the market
  did move that much between sessions), not noise to mask.

## Consequences

- `trailing_return`, `forward_return`, and `divergence` require new tests
  covering session-boundary behavior alongside their existing ordinary-gap
  tests.
- Event counts near session boundaries will shrink, concentrated at longer
  horizons (e.g. a 300-second horizon can't resolve if the session ends in
  90 seconds). This is expected and correctly reflects the account's real
  constraint — not a bug to fix.
- EXP-001 remains a valid, preserved record of the pre-session-scoping
  methodology (wall-clock windows, no session filtering). It is not
  superseded as a *finding* — only as the *current* methodology. A new
  experiment, EXP-002, re-runs H001 under session-scoped windows for a
  like-for-like comparison against the account's actual constraints, with
  its own config (`configs/experiments/gc_ym_rsi_v002.yaml`) rather than
  mutating `gc_ym_rsi_v001.yaml`.
- RSI's cross-session design must stay clearly documented (already is, in
  `momentum.py`'s docstring) so future readers don't assume it follows the
  same session rule as the return-window functions.

## Revisit conditions

- Revisit if the account's execution model changes (e.g. a future account
  type permits holding across a session boundary) — this constraint is
  downstream of the forced-flat-at-close rule, not an intrinsic property of
  the data.
- Revisit the RSI exemption if evidence emerges that halt-spanning price
  jumps materially distort RSI-driven event timing in a way that matters
  economically — currently a reasoned judgment call, not a measured one.

## References

- CLAUDE.md Section 1.3, Section 2.8, Section 18
- `notebooks/01_data_exploration.ipynb` (gap characterization)
- `docs/experiments.md` EXP-001 (baseline result under wall-clock windows)
- [ADR-0006](0006-chronological-out-of-sample-holdout.md) (orthogonal
  sample-construction decision, same authority-hierarchy rationale)
