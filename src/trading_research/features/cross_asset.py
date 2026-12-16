"""Cross-asset contemporaneous-return residual feature (H011).

Pure calculation only (ADR-0004: features compute information, they do not
make trading decisions) -- this module computes the residual series
`epsilon_GC,t = r_GC,t - r_hat_GC,t` described in CLAUDE.md Section 1.2 and
`docs/hypotheses.md` H011. It does not threshold it into an event/signal;
that belongs downstream in `signals/`, same separation `divergence.py`
already follows for the GC/YM case this feature is meant to compete with.

Definition
----------
For a target market (GC) and a set of reference markets (e.g. YM, ZN, 6E),
each ticking asynchronously on its own timestamp grid:

1. Compute each series' own **contemporaneous** trailing return over
   `return_lookback_seconds`, independently, using each series' native
   timestamps and its own session ids (via `returns.trailing_return`,
   session-aware per ADR-0007 -- this never lets a return window silently
   cross a halt or the weekly close). H011's Test plan Step 3 specifies
   this as a **1-second** return, distinct from `divergence()`'s own
   30-second `lookback_seconds` -- the two features are deliberately
   different horizons, not the same calculation reused.
2. Asof-align each reference series' contemporaneous return onto the
   target's timestamp grid (`join_asof`, `strategy="backward"`), nulling
   any match whose reference-side session had already ended before the
   target-side session began -- exactly `divergence.py`'s ADR-0007
   session-boundary logic, applied independently per reference leg (not a
   four-way inner join -- EXP-020 found that would disproportionately
   drop overnight observations, especially through ZN, the thinnest-
   trading of the four symbols).
3. Fit `r_GC = beta_0 + beta_1*r_ref_1 + ... + beta_k*r_ref_k` by ordinary
   least squares -- **refit once per target session**, using only the
   trailing `regression_window_sessions` sessions strictly *before* the
   current one (never the current session's own data, and never a future
   session's). Apply that session's fixed beta to every row in the
   session (using each row's own contemporaneous reference returns) to
   get `r_hat_GC,t`.
4. `epsilon_GC,t = r_GC,t - r_hat_GC,t` (raw, unstandardized residual).
5. Standardize causally, identically to `divergence()`: divide by
   `realized_volatility(raw_residual, standardize_window).shift(1)` --
   the standardizing volatility at t uses only raw-residual observations
   strictly before t, so the result is usable as a live signal at t
   without looking at its own future contribution to its own denominator.

Why per-session refit, not per-row rolling OLS
------------------------------------------------
A literal rolling OLS re-fit at every row (~9.4M GC rows in the acquired
sample) would mean ~9.4M small matrix solves for a first-pass feature --
computationally excessive, and arguably over-precise: coefficients
re-estimated from a single incremental tick are dominated by noise, not
new information. A per-session refit is the same "keep it simple" choice
guiding every other parameter in this project (CLAUDE.md Section 2.1,
Section 9) and aligns naturally with ADR-0007's session boundaries -- no
separate cross-session leakage argument is needed, since a session's own
data is never in its own fitting window by construction.

`regression_window_sessions` is a caller-supplied parameter (not
hardcoded here), same as `divergence()`'s `lookback_seconds`/
`standardize_window` -- the pre-specified value used for H011 (and the
data-driven reasoning behind it) belongs in the calling notebook/config,
not in this module.

Session ids are required, not optional (deviation from `divergence()`'s
opt-in pattern)
-----------------------------------------------------------------------
`divergence()` and `trailing_return()`/`forward_return()` treat session-
awareness as opt-in because the underlying calculation is well-defined
without it (a wall-clock lookback still means something even if session
boundaries are ignored). Here, session ids are load-bearing to the
calculation itself -- "the trailing N sessions" has no meaning without a
session partition -- so `target_session_ids`/`reference_session_ids` are
required arguments, not optional ones. This is a deliberate difference
from the rest of `features/`, not an oversight.

Minimum-sample safety floor
-----------------------------
A session is only fit if its trailing window contains at least
`20 * (k + 1)` complete-case rows, where `k` is the number of reference
series and `k + 1` is the number of OLS parameters (intercept + k slopes)
-- a conventional "~20 observations per parameter" rule of thumb for a
minimally stable OLS fit, not tuned to this dataset. Sessions that don't
clear this floor (in addition to the first `regression_window_sessions`
sessions, which have no trailing window at all) get a null residual for
every row in that session, following the same "insufficient history ->
null, never drop rows" convention as every other feature in this project.

Null propagation
-----------------
`epsilon_GC,t` is null wherever:

- the target's own contemporaneous return is null (insufficient trailing
  history, or the lookback would cross the target's own session
  boundary),
- any reference leg's aligned contemporaneous return is null (no asof
  match, insufficient reference-side history, or the match crosses a
  session boundary) -- a residual is not computable without every
  regressor, so one missing leg nulls the whole row, not just that leg,
- the row's session hasn't accumulated `regression_window_sessions` prior
  sessions yet, or the trailing window's complete-case row count doesn't
  clear the minimum-sample floor above, or
- the lagged standardizing volatility (step 5) is null or exactly zero.
"""

from __future__ import annotations

import numpy as np
import polars as pl

from trading_research.features.returns import trailing_return
from trading_research.features.volatility import realized_volatility

_TS_COL = "__ts__"
_TARGET_SESSION_COL = "__target_session__"
_TARGET_SESSION_START_COL = "__target_session_start__"

# "~20 observations per parameter" rule of thumb for a minimally stable
# OLS fit -- a conventional floor, not tuned to this dataset.
_MIN_OBS_PER_PARAM = 20


def cross_asset_residual(
    target_prices: pl.Series,
    target_timestamps: pl.Series,
    target_session_ids: pl.Series,
    reference_prices: dict[str, pl.Series],
    reference_timestamps: dict[str, pl.Series],
    reference_session_ids: dict[str, pl.Series],
    return_lookback_seconds: int,
    regression_window_sessions: int,
    standardize_window: int,
) -> pl.Series:
    """Standardized cross-asset residual `epsilon_GC,t` (H011).

    See module docstring for the full definition, the per-session-refit
    rationale, the required-session-ids design note, the minimum-sample
    safety floor, and the null-propagation rules.

    Args:
        target_prices: target market price series (e.g. GC), in timestamp
            order.
        target_timestamps: target market timestamps, sorted ascending,
            same length as `target_prices`.
        target_session_ids: target market session ids (e.g. from
            `data.sessions.session_id`), same length as `target_prices`.
            Required (see module docstring).
        reference_prices: `{symbol: price series}` for each reference
            market (e.g. `{"YM.v.0": ..., "ZN.v.0": ..., "6E.v.0": ...}`).
            Must be non-empty. Iteration order determines (but does not
            otherwise affect) the internal regression design matrix's
            column order.
        reference_timestamps: `{symbol: timestamp series}`, same keys as
            `reference_prices`, each sorted ascending.
        reference_session_ids: `{symbol: session id series}`, same keys as
            `reference_prices`.
        return_lookback_seconds: contemporaneous-return window, in
            seconds, forwarded to `trailing_return` for the target and
            every reference series (time-based, matching
            `trailing_return`'s semantics). H011 uses 1 (a 1-second
            return), deliberately distinct from `divergence()`'s own
            30-second `lookback_seconds`.
        regression_window_sessions: number of trailing sessions (strictly
            before the current one) used to fit each session's OLS beta.
            Must be >= 1. The first `regression_window_sessions` sessions
            of the input have no valid trailing window and are entirely
            null.
        standardize_window: standardizing volatility window, in trailing
            raw-residual observations (bars on the target's own grid),
            forwarded to `realized_volatility` -- same parameter role as
            `divergence()`'s `standardize_window`, and typically passed
            the same value for direct comparability between the two
            features (H011 Test plan Step 3).

    Returns:
        A `pl.Series` named "cross_asset_residual", the same length as
        `target_prices`/`target_timestamps` and positionally aligned with
        them, with nulls per the module docstring's null-propagation
        rules.

    Raises:
        ValueError: if any series-length mismatch is found, if any
            timestamp series is not sorted ascending, if `reference_prices`
            is empty, if `reference_timestamps`/`reference_session_ids`
            don't have exactly the same keys as `reference_prices`, if
            `return_lookback_seconds < 1`, if `regression_window_sessions
            < 1`, or if `standardize_window < 2` (raised by
            `realized_volatility`).
    """
    _validate(target_prices, target_timestamps)
    if len(target_session_ids) != len(target_prices):
        raise ValueError(
            f"target_session_ids must be the same length as target_prices, got "
            f"{len(target_session_ids)} and {len(target_prices)}"
        )
    if not reference_prices:
        raise ValueError("reference_prices must be non-empty")
    if set(reference_timestamps) != set(reference_prices):
        raise ValueError("reference_timestamps must have exactly the same keys as reference_prices")
    if set(reference_session_ids) != set(reference_prices):
        raise ValueError("reference_session_ids must have exactly the same keys as reference_prices")
    for name, prices in reference_prices.items():
        _validate(prices, reference_timestamps[name])
        if len(reference_session_ids[name]) != len(prices):
            raise ValueError(
                f"reference_session_ids[{name!r}] must be the same length as "
                f"reference_prices[{name!r}], got "
                f"{len(reference_session_ids[name])} and {len(prices)}"
            )
    if return_lookback_seconds < 1:
        raise ValueError(f"return_lookback_seconds must be >= 1, got {return_lookback_seconds}")
    if regression_window_sessions < 1:
        raise ValueError(
            f"regression_window_sessions must be >= 1, got {regression_window_sessions}"
        )

    n = len(target_timestamps)
    if n == 0:
        return pl.Series("cross_asset_residual", [], dtype=pl.Float64)

    target_return = trailing_return(
        target_prices,
        target_timestamps,
        return_lookback_seconds,
        kind="log",
        session_ids=target_session_ids,
    )

    ref_names = list(reference_prices)
    aligned_columns = {}
    for name in ref_names:
        ref_return = trailing_return(
            reference_prices[name],
            reference_timestamps[name],
            return_lookback_seconds,
            kind="log",
            session_ids=reference_session_ids[name],
        )
        aligned_columns[name] = _align_reference_return(
            target_timestamps,
            target_session_ids,
            reference_timestamps[name],
            reference_session_ids[name],
            ref_return,
        )

    frame = pl.DataFrame({"__y__": target_return, **{f"__x_{n_}__": aligned_columns[n_] for n_ in ref_names}})

    # `.to_numpy()` maps polars null -> numpy NaN for float columns (verified
    # separately), so `np.isfinite` below catches both "null" and any
    # genuine NaN (e.g. a degenerate log-return) identically -- no separate
    # null-vs-NaN handling needed.
    y = frame["__y__"].to_numpy()
    x_cols = [f"__x_{name}__" for name in ref_names]
    x = frame.select(x_cols).to_numpy()
    session = target_session_ids.to_numpy()

    k = len(ref_names)
    n_params = k + 1
    min_fit_rows = _MIN_OBS_PER_PARAM * n_params

    design = np.column_stack([np.ones(n), x])
    row_valid = np.isfinite(y) & np.all(np.isfinite(x), axis=1)

    y_hat = np.full(n, np.nan)

    unique_sessions = np.unique(session)
    for s in unique_sessions:
        if s < regression_window_sessions:
            continue  # not enough prior sessions yet -- stays null

        window_start = int(np.searchsorted(session, s - regression_window_sessions, side="left"))
        window_end = int(np.searchsorted(session, s, side="left"))  # == start of session s
        fit_mask = row_valid[window_start:window_end]
        if fit_mask.sum() < min_fit_rows:
            continue  # doesn't clear the minimum-sample floor -- stays null

        x_fit = design[window_start:window_end][fit_mask]
        y_fit = y[window_start:window_end][fit_mask]
        beta, *_ = np.linalg.lstsq(x_fit, y_fit, rcond=None)

        session_start = window_end
        session_end = int(np.searchsorted(session, s, side="right"))
        y_hat[session_start:session_end] = design[session_start:session_end] @ beta

    # `y - y_hat` is a plain numpy array: unfit sessions/incomplete rows
    # carry real NaN (from `np.nan` seeding / NaN propagation through the
    # matmul above), not polars null. `fill_nan(None)` converts those to
    # actual null so `realized_volatility`'s null-aware rolling window (and
    # everything downstream) treats them as "insufficient data", not as a
    # real numeric residual of value NaN.
    raw_residual = pl.Series("__raw_residual__", y - y_hat).fill_nan(None)

    lagged_vol = realized_volatility(raw_residual, standardize_window).shift(1)
    safe_vol = lagged_vol.replace(0.0, None)

    return (raw_residual / safe_vol).rename("cross_asset_residual")


def _align_reference_return(
    target_timestamps: pl.Series,
    target_session_ids: pl.Series,
    reference_timestamps: pl.Series,
    reference_session_ids: pl.Series,
    reference_return: pl.Series,
) -> pl.Series:
    """Asof-backward-align `reference_return` onto `target_timestamps`,
    nulling any match whose reference-side session had already ended
    before the target-side session began. Same algorithm as
    `divergence.py`'s cross-series alignment (see that module's docstring
    for the full rationale); duplicated here in a self-contained,
    independently-tested form rather than refactored into a shared helper,
    to avoid touching `divergence.py`'s already-validated, published
    behavior for an unrelated feature.
    """
    n = len(target_timestamps)

    ref_frame = pl.DataFrame(
        {
            _TS_COL: reference_timestamps,
            "__reference_return__": reference_return,
            "__reference_session__": reference_session_ids,
        }
    )
    ref_bounds = ref_frame.group_by("__reference_session__").agg(
        pl.col(_TS_COL).max().alias("__reference_session_end__")
    )
    ref_frame = ref_frame.join(ref_bounds, on="__reference_session__", how="left")

    target_frame = pl.DataFrame({_TS_COL: target_timestamps, _TARGET_SESSION_COL: target_session_ids})
    target_bounds = target_frame.group_by(_TARGET_SESSION_COL).agg(
        pl.col(_TS_COL).min().alias(_TARGET_SESSION_START_COL)
    )
    target_frame = target_frame.join(target_bounds, on=_TARGET_SESSION_COL, how="left")

    aligned = target_frame.join_asof(ref_frame, on=_TS_COL, strategy="backward")

    ref_session_end = aligned["__reference_session_end__"]
    target_session_start = aligned[_TARGET_SESSION_START_COL]
    same_real_session = (
        ref_session_end.is_not_null()
        & target_session_start.is_not_null()
        & (ref_session_end >= target_session_start)
    )
    result = aligned["__reference_return__"]
    return result.zip_with(same_real_session, pl.Series([None] * n, dtype=result.dtype))


def _validate(prices: pl.Series, timestamps: pl.Series) -> None:
    if len(prices) != len(timestamps):
        raise ValueError(
            f"prices and timestamps must have equal length, got "
            f"{len(prices)} and {len(timestamps)}"
        )
    if not timestamps.is_sorted():
        raise ValueError("timestamps must be sorted ascending")
