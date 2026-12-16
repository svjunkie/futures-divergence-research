"""Rolling volatility and standardized-return calculations.

These are pure, row-based feature calculations (ADR-0004: features compute
information, they do not make trading decisions). Every function operates on
bar positions, not wall-clock time: a `window` of 30 means "the trailing 30
bars", not "the trailing 30 seconds". The curated `ohlcv-1s` data this module
is expected to run against has gaps -- a bar only exists when a trade occurs
(a confirmed real sample had bars at :00, :01, :02, :04, :05 with :03
missing) -- so a row-based window over that data is a window over unevenly
spaced observations in wall-clock time, not a fixed-duration window. Callers
that need a duration-true window must resample/align the input series to a
regular grid before calling these functions; this module does not do that
for them.

Functions take and return `pl.Series`, preserve input length, and are
positionally aligned with the input -- nulls mark "undefined", rows are
never dropped.
"""

from __future__ import annotations

import polars as pl


def realized_volatility(returns: pl.Series, window: int) -> pl.Series:
    """Rolling sample standard deviation of `returns` over the trailing `window` bars.

    Uses Polars' `rolling_std` with `ddof=1` (sample std, matching
    `numpy.std(..., ddof=1)`), over a trailing row-based window (see module
    docstring re: gappy bar data -- this is `window` bars, not `window`
    seconds).

    Null handling: the result is null for the first `window - 1` positions
    (insufficient history), and follows Polars' default rolling-window null
    propagation for any window that contains a null `returns` value -- i.e.
    a null anywhere inside the trailing window makes that position's output
    null too (Polars does not silently skip nulls inside a rolling window
    by default). This means a single null in `returns` (e.g. the first
    element of `log_return`'s output) will make the next `window - 1`
    positions null as well, not just the position at the null itself.

    Args:
        returns: input return series (e.g. from
            `trading_research.features.returns.log_return`). Not computed
            here -- this module consumes a returns series, it doesn't
            produce one.
        window: trailing window size in bars. Must be >= 2 (a standard
            deviation is undefined for fewer than 2 observations); ddof=1
            makes a single-observation window's variance divide by zero.

    Returns:
        A `pl.Series` the same length as `returns`, positionally aligned,
        with nulls wherever the trailing window is incomplete or contains
        a null input.

    Raises:
        ValueError: if `window < 2`.
    """
    if window < 2:
        raise ValueError(f"window must be >= 2 for a sample std (ddof=1), got {window}")

    return returns.rolling_std(window_size=window, ddof=1)


def standardized_return(returns: pl.Series, window: int) -> pl.Series:
    """Z-score `returns[t]` by the concurrent realized volatility over the trailing `window` bars.

    Concurrent (not lagged) volatility: `standardized_return[t] =
    returns[t] / realized_volatility(returns, window)[t]`, where the
    volatility estimate at `t` is computed over the window ending at and
    including `t` -- i.e. `returns[t]` is one of the `window` observations
    that go into its own denominator. This is a deliberate choice, not an
    accident: it matches the conventional "return divided by concurrent
    realized vol" standardization used for building a comparable
    displacement/z-score measure across series (e.g. the GC-vs-YM
    divergence measure this function is expected to feed into), and it
    avoids introducing an extra lag parameter here. Callers that need a
    strictly-causal (ex-ante) standardization -- volatility estimated only
    from returns strictly before `t` -- should shift the volatility series
    themselves, e.g. `realized_volatility(returns, window).shift(1)`,
    before dividing, rather than relying on this function to do it.

    Null / zero-volatility handling: null wherever
    `realized_volatility(returns, window)` is null (insufficient history or
    a null inside the window), and also null wherever that volatility is
    exactly zero (e.g. a constant-return window) -- division by zero is
    avoided by returning null rather than raising or producing inf/nan.

    Args:
        returns: input return series (e.g. from
            `trading_research.features.returns.log_return`).
        window: trailing window size in bars, forwarded to
            `realized_volatility`. Must be >= 2.

    Returns:
        A `pl.Series` the same length as `returns`, positionally aligned,
        with nulls wherever volatility is null or zero.

    Raises:
        ValueError: if `window < 2`.
    """
    vol = realized_volatility(returns, window)
    safe_vol = vol.replace(0.0, None)
    return returns / safe_vol
