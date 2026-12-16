"""Momentum features: Wilder's Relative Strength Index (RSI).

Pure calculation only (CLAUDE.md Section 2.3 / Section 7) — this module
computes information, it does not decide anything (e.g. "RSI < 50 -> buy"
belongs in `signals/`, not here, per ADR-0004).

IMPORTANT — bar-sequence based, not time based
------------------------------------------------
`rsi(prices, period=14)` treats `period` as "the last 14 rows of the input
Series," full stop. It has no timestamp parameter and makes no attempt to
normalize for elapsed wall-clock time between rows.

The curated `ohlcv-1s` GC/YM data this is meant to run against only has a bar
when a trade occurs in that second, so consecutive rows are *not* always one
calendar second apart. A confirmed real sample had bars at :00, :01, :02,
:04, :05 — second :03 is simply missing, not filled with a zero-volume bar.

This means RSI(14) computed here can span very different amounts of real
elapsed time depending on how gappy the tape was: 14 consecutive bars during
a busy, liquid stretch might cover ~14 seconds, while 14 consecutive bars
during an illiquid, gappy stretch (rolls, off-hours, thin liquidity) could
cover a minute or more. This is a deliberate modeling choice for V1 (row-
based, matching the classic RSI definition most references assume a
regularly-spaced series), not an oversight — but it has real consequences
for anyone conditioning on RSI in an event study or signal downstream, so it
is called out here rather than left to be discovered by surprise. Revisit as
a genuine time-weighted variant if gappy periods turn out to distort results
(see CLAUDE.md Section 4.4 on continuous-contract gaps and ADR governance).

Cross-session by design (ADR-0007) — deliberately not exempted the way the
paragraph above might suggest: unlike `features/returns.py`'s
`trailing_return`/`forward_return` and `features/divergence.py`'s
`divergence`, this function has no session-awareness parameter and is not
expected to gain one. RSI is a state description, not a claimed
time-bounded return, and is not itself a tradeable position subject to the
account's forced-flat-at-session-close constraint — nothing requires
quarantining its lookback to a single session. This is a deliberate,
documented exception (see ADR-0007's "Alternatives considered" for the one
accepted cost: Wilder's EMA smoothing lets a halt-spanning price jump's
influence decay gradually into the next several session-open RSI readings,
treated as real information, not noise).
"""

from __future__ import annotations

import polars as pl


def _rsi_from_averages(avg_gain: float, avg_loss: float) -> float:
    """RSI from a pair of (possibly zero) smoothed average gain/loss.

    avg_loss == 0 -> RSI = 100, *except* when avg_gain is also 0 (i.e. no
    price movement at all over the window), in which case RSI = 50 by
    convention — there's no basis to call that "all gains" or "all losses."
    """
    if avg_loss == 0.0:
        return 50.0 if avg_gain == 0.0 else 100.0
    rs = avg_gain / avg_loss
    return 100.0 - 100.0 / (1.0 + rs)


def rsi(prices: pl.Series, period: int = 14) -> pl.Series:
    """Wilder's RSI, computed over bar sequence (see module docstring).

    Classic formula:
      - price changes = prices.diff()
      - gains = max(change, 0), losses = max(-change, 0)
      - first smoothed avg_gain/avg_loss = simple mean of the first `period`
        gains/losses (i.e. the first `period` price changes)
      - subsequent values use Wilder's smoothing, an EMA with alpha =
        1/period:
            avg_gain_t = (avg_gain_{t-1} * (period - 1) + gain_t) / period
        (same recursion for avg_loss)
      - RS = avg_gain / avg_loss; RSI = 100 - 100 / (1 + RS)
      - avg_loss == 0 -> RSI = 100, unless avg_gain is also 0 -> RSI = 50
        (see `_rsi_from_averages`).

    The first `period` bars are null (insufficient history to seed the
    average); the first non-null value appears at index `period` (i.e. a
    Series of length `period + 1` produces exactly one non-null value).
    Output is the same length as `prices`, positionally aligned — no rows
    are ever dropped.

    Args:
        prices: price series (e.g. close prices), in bar order.
        period: Wilder smoothing window, in bars (not seconds). Must be >= 1.

    Returns:
        pl.Series of dtype Float64, named "rsi", same length as `prices`.
    """
    if period < 1:
        raise ValueError(f"period must be >= 1, got {period}")

    n = len(prices)
    if n < period + 1:
        return pl.Series("rsi", [None] * n, dtype=pl.Float64)

    changes = prices.diff()
    gains = changes.clip(lower_bound=0)
    losses = (-changes).clip(lower_bound=0)

    # First average = simple mean of the first `period` changes (indices
    # 1..period of `changes`; index 0 is null from `.diff()`).
    seed_gain = gains[1 : period + 1].mean()
    seed_loss = losses[1 : period + 1].mean()

    # Wilder's recursion avg_t = (avg_{t-1} * (period - 1) + x_t) / period is
    # exactly an EMA with alpha = 1/period, adjust=False, seeded by avg_t at
    # t=0 rather than by x_0 itself. Prepending the seed as element 0 and
    # running ewm_mean gets both the seed (reproduced unchanged at index 0)
    # and the recursion for everything after it in one vectorized pass.
    tail_gains = gains[period + 1 :].to_list()
    tail_losses = losses[period + 1 :].to_list()

    smoothed_gain = pl.Series([seed_gain, *tail_gains]).ewm_mean(alpha=1 / period, adjust=False)
    smoothed_loss = pl.Series([seed_loss, *tail_losses]).ewm_mean(alpha=1 / period, adjust=False)

    values: list[float | None] = [None] * period
    values.extend(
        _rsi_from_averages(ag, al)
        for ag, al in zip(smoothed_gain.to_list(), smoothed_loss.to_list())
    )

    return pl.Series("rsi", values, dtype=pl.Float64)
