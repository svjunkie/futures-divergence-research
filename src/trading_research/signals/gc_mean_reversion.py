"""GC mean-reversion candidate-event signal (H001).

Per ADR-0004, `src/trading_research/features/` computes pure information
(divergence, RSI); this module combines those features into a candidate
trade-event definition and owns the thresholds. It does not compute
divergence or RSI itself -- callers pass already-computed feature series in.

H001 (docs/hypotheses.md) states the condition as: GC diverges negatively
from YM (`divergence <= -divergence_threshold_sigma`) while GC RSI(14) is
below a threshold (`rsi < rsi_threshold`).

Null handling
-------------
Both `divergence` (features/divergence.py) and `rsi` (features/momentum.py)
are null during their respective warm-up/insufficient-history periods. A
null input here is treated as "condition not demonstrated" -> False, not
propagated as null. This is a deliberate choice: an event-detection trigger
is consumed downstream by `backtest.events.detect_events`, which expects a
boolean trigger series it can scan for True/False crossings. Propagating
nulls would either force `detect_events` to special-case null (ambiguous:
should an unknown condition ever "fire" a mean-reversion event? no) or
silently coerce to False regardless -- so we make that choice once, here,
and document it, rather than let it happen implicitly downstream.
"""

from __future__ import annotations

import polars as pl


def mean_reversion_conditions(
    divergence: pl.Series,
    rsi: pl.Series,
    divergence_threshold_sigma: float,
    rsi_threshold: float,
) -> pl.DataFrame:
    """Boolean trigger conditions for the GC mean-reversion candidate event (H001).

    Args:
        divergence: standardized GC-vs-YM divergence series (D_t), from
            `features.divergence.divergence`. Nulls treated as
            "not triggered".
        rsi: GC RSI(14) series, from `features.momentum.rsi`. Nulls treated
            as "not triggered".
        divergence_threshold_sigma: trigger when
            `divergence <= -divergence_threshold_sigma` (negative
            displacement beyond this many standard deviations). Must be > 0.
        rsi_threshold: trigger when `rsi < rsi_threshold`.

    Returns:
        A `pl.DataFrame` with the same length as `divergence`/`rsi`,
        positionally aligned, with three boolean columns:
        `divergence_trigger`, `rsi_trigger`, `combined_trigger` (the
        elementwise AND of the first two).

    Raises:
        ValueError: if `divergence` and `rsi` have different lengths, or if
            `divergence_threshold_sigma <= 0`.
    """
    if len(divergence) != len(rsi):
        raise ValueError(
            f"divergence and rsi must have equal length, got {len(divergence)} and {len(rsi)}"
        )
    if divergence_threshold_sigma <= 0:
        raise ValueError(
            f"divergence_threshold_sigma must be > 0, got {divergence_threshold_sigma}"
        )

    divergence_trigger = (divergence <= -divergence_threshold_sigma).fill_null(False)
    rsi_trigger = (rsi < rsi_threshold).fill_null(False)
    combined_trigger = divergence_trigger & rsi_trigger

    return pl.DataFrame(
        {
            "divergence_trigger": divergence_trigger,
            "rsi_trigger": rsi_trigger,
            "combined_trigger": combined_trigger,
        }
    )


def convergence_trigger(
    divergence: pl.Series,
    exit_threshold_sigma: float,
) -> pl.Series:
    """Boolean "has converged" trigger for exiting a mean-reversion event (H003).

    H001/H002 enter on a *negative* divergence displacement
    (`divergence <= -divergence_threshold_sigma`); this is the corresponding
    exit-side condition -- convergence back toward zero -- not a mirror-image
    entry. Deliberately a separate parameter from `divergence_threshold_sigma`
    (see H003's Motivation in docs/hypotheses.md): "how unusual must
    displacement be to enter" and "how much reversion counts as done" are
    different economic questions that happen to share units, so reusing the
    entry threshold's value for the exit would be close to degenerate (entry
    fires right at `-divergence_threshold_sigma`, so an identical-magnitude
    exit trigger would often fire almost immediately). The a priori default
    is `exit_threshold_sigma=0.0` -- convergence means D_t has crossed back
    through zero, the simplest, least-arbitrary choice, not a value tuned to
    look good.

    Args:
        divergence: standardized GC-vs-YM divergence series (D_t), from
            `features.divergence.divergence`. Nulls treated as
            "not converged" (mirrors `mean_reversion_conditions`'s null
            handling -- see that function's docstring for the rationale).
        exit_threshold_sigma: trigger when
            `divergence >= -exit_threshold_sigma`. Must be >= 0. 0.0 means
            "back to or above zero"; a positive value means "still somewhat
            negative but recovering" is already enough.

    Returns:
        A boolean `pl.Series` named "convergence_trigger", same length as
        `divergence`, no nulls.

    Raises:
        ValueError: if `exit_threshold_sigma < 0`.
    """
    if exit_threshold_sigma < 0:
        raise ValueError(f"exit_threshold_sigma must be >= 0, got {exit_threshold_sigma}")
    return (divergence >= -exit_threshold_sigma).fill_null(False).rename("convergence_trigger")
