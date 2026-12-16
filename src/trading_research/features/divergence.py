"""GC/YM relative-displacement (divergence) feature.

Pure calculation only (ADR-0004: features compute information, they do not
make trading decisions). This module computes the continuous D_t series
described in CLAUDE.md Section 1.1 -- it does not threshold it into an
event/signal; that belongs downstream in `signals/` (e.g. consuming this
module's output against `configs/research.yaml`'s
`divergence.threshold_sigma`).

Definition of D_t
------------------
For a target market (e.g. GC) and a reference market (e.g. YM), which tick
asynchronously and do not share a timestamp grid:

1. Compute each series' own trailing return over `lookback_seconds`,
   independently, using each series' native timestamps (via
   `returns.trailing_return` -- this respects each series' own gap
   pattern rather than forcing a shared grid before differencing).
2. Asof-align the reference series' trailing-return values onto the
   target's timestamp grid (`join_asof`, `strategy="backward"`): for each
   target timestamp, take the reference's trailing return as of the
   latest reference observation at or before that target timestamp.
3. Take the difference: target's own trailing return minus the
   asof-aligned reference trailing return. This is the raw (unstandardized)
   displacement.
4. Standardize that difference series so it is expressed in "how many
   standard deviations of typical divergence" (matching CLAUDE.md Section
   8's example config, where a downstream layer thresholds on
   `threshold_sigma`).

Causality choice for step 4
----------------------------
`volatility.standardized_return` deliberately uses *concurrent* volatility
(the standardizing window includes the current observation) -- appropriate
for a general-purpose z-score, but wrong here. D_t at time t is meant to be
usable as a live signal at t: if the standardizing volatility estimate at
t is allowed to include the current raw-divergence observation itself,
D_t is not something a live system could have computed at t without
seeing its own future contribution to its own denominator, and per-bar
information leaks into the very quantity being tested for predictive
power. This module therefore computes standardization deviation
strictly causally: `realized_volatility(raw_divergence,
standardize_window).shift(1)` -- the volatility estimate at t uses only
the `standardize_window` raw-divergence observations strictly before t --
then divides manually, rather than calling `standardized_return` directly
(exactly the escape hatch its docstring describes).

Null propagation
-----------------
No condition needs special-casing: Polars propagates null through
arithmetic and through `rolling_std`'s window (a null anywhere in a
rolling window nulls that window's output; see `volatility.py`). D_t is
therefore automatically null wherever:

- the target's own trailing_return is null (insufficient trailing history
  on the target side),
- the reference's trailing_return is null at the asof-matched anchor
  (insufficient trailing history on the reference side),
- there is no reference observation at or before a given target
  timestamp (no valid backward asof match -- e.g. a target timestamp
  earlier than any reference observation),
- the lagged standardizing volatility is null (insufficient history to
  fill `standardize_window` raw-divergence observations strictly before
  t, or a null within that window), or
- the lagged standardizing volatility is exactly zero (avoided via
  division by null rather than producing inf/nan).

Session-awareness (ADR-0007, opt-in)
-------------------------------------
`target_session_ids`/`reference_session_ids` are optional and must be
supplied together (both or neither). When both are supplied:

1. Each is forwarded to the corresponding series' own `trailing_return`
   call (`target_session_ids` to the target's, `reference_session_ids` to
   the reference's) -- so each series' own trailing return is null
   whenever *its own* lookback window would cross *its own* session
   boundary, exactly as `trailing_return` already does when used directly.
2. The cross-series `join_asof` alignment additionally nulls the matched
   reference value whenever the reference observation it matched to
   belongs to a session that had already ended before the target's own
   session began. GC and YM do not necessarily halt at identical wall-clock
   moments, and each series is independently session-numbered by
   `data.sessions.session_id` -- so raw integer session ids are never
   compared across the two series (id 3 on GC has no relationship to id 3
   on YM). Instead this module computes each series' own session
   boundaries (the min/max timestamp within each of its sessions) and
   compares those actual wall-clock spans: a match is kept only if the
   reference-side session's end timestamp is at or after the target-side
   session's start timestamp. This is what specifically prevents a
   Sunday-open GC bar from asof-matching a stale Friday-close YM value --
   raw ids alone can't detect that, since GC's Sunday session and YM's
   Friday session are simply two arbitrary, independently-numbered
   sessions on their own respective series; only comparing their actual
   time spans reveals the gap between them.

When neither `target_session_ids` nor `reference_session_ids` is supplied,
behavior is byte-for-byte identical to omitting them entirely.
"""

from __future__ import annotations

import polars as pl

from trading_research.features.returns import trailing_return
from trading_research.features.volatility import realized_volatility

_TS_COL = "__ts__"
_REF_TRAILING_RETURN_COL = "__reference_trailing_return__"
_REF_SESSION_COL = "__reference_session__"
_REF_SESSION_END_COL = "__reference_session_end__"
_TARGET_SESSION_COL = "__target_session__"
_TARGET_SESSION_START_COL = "__target_session_start__"


def divergence(
    target_prices: pl.Series,
    target_timestamps: pl.Series,
    reference_prices: pl.Series,
    reference_timestamps: pl.Series,
    lookback_seconds: int,
    standardize_window: int,
    target_session_ids: pl.Series | None = None,
    reference_session_ids: pl.Series | None = None,
) -> pl.Series:
    """D_t: standardized GC-vs-YM (target-vs-reference) relative displacement.

    See module docstring for the full definition, the causal-standardization
    rationale, the null-propagation rules, and the session-awareness
    (ADR-0007) behavior of `target_session_ids`/`reference_session_ids`.

    Args:
        target_prices: target market price series (e.g. GC), in timestamp
            order.
        target_timestamps: target market timestamps, sorted ascending,
            same length as `target_prices`.
        reference_prices: reference market price series (e.g. YM), in
            timestamp order. Ticks on its own, generally asynchronous,
            timestamp grid -- need not align with `target_timestamps`.
        reference_timestamps: reference market timestamps, sorted
            ascending, same length as `reference_prices`.
        lookback_seconds: trailing-return window, in seconds, forwarded to
            `trailing_return` for both series (time-based, matching
            `trailing_return`'s semantics).
        standardize_window: standardizing volatility window, in trailing
            raw-divergence observations (bars on the target's own grid),
            forwarded to `realized_volatility` (row-based, matching
            `realized_volatility`'s semantics -- deliberately a distinct
            parameter from `lookback_seconds`, which is time-based).
        target_session_ids: optional, e.g. from `data.sessions.session_id`
            applied to `target_timestamps`. Same length as `target_prices`.
            Must be supplied together with `reference_session_ids` (both or
            neither) -- see module docstring.
        reference_session_ids: optional, e.g. from `data.sessions.session_id`
            applied to `reference_timestamps`. Same length as
            `reference_prices`. Must be supplied together with
            `target_session_ids` (both or neither) -- see module docstring.

    Returns:
        A `pl.Series` named "divergence", the same length as
        `target_prices`/`target_timestamps` and positionally aligned with
        them, with nulls per the module docstring's null-propagation
        rules.

    Raises:
        ValueError: if `target_prices`/`target_timestamps` lengths
            mismatch, if `reference_prices`/`reference_timestamps` lengths
            mismatch, if either timestamp series is not sorted ascending,
            if `standardize_window < 2` (raised by `realized_volatility`),
            if `target_session_ids`/`reference_session_ids` are supplied
            one without the other, or if either has a length mismatch with
            its corresponding price series.
    """
    _validate(target_prices, target_timestamps)
    _validate(reference_prices, reference_timestamps)

    if (target_session_ids is None) != (reference_session_ids is None):
        raise ValueError(
            "target_session_ids and reference_session_ids must be supplied "
            "together (both or neither)"
        )
    use_sessions = target_session_ids is not None and reference_session_ids is not None
    if target_session_ids is not None and len(target_session_ids) != len(target_prices):
        raise ValueError(
            f"target_session_ids must be the same length as target_prices, got "
            f"{len(target_session_ids)} and {len(target_prices)}"
        )
    if reference_session_ids is not None and len(reference_session_ids) != len(reference_prices):
        raise ValueError(
            f"reference_session_ids must be the same length as reference_prices, got "
            f"{len(reference_session_ids)} and {len(reference_prices)}"
        )

    n = len(target_timestamps)
    if n == 0:
        return pl.Series("divergence", [], dtype=pl.Float64)

    target_trailing = trailing_return(
        target_prices, target_timestamps, lookback_seconds, session_ids=target_session_ids
    )
    reference_trailing = trailing_return(
        reference_prices, reference_timestamps, lookback_seconds, session_ids=reference_session_ids
    )

    target_frame_data = {_TS_COL: target_timestamps}
    reference_frame_data = {
        _TS_COL: reference_timestamps,
        _REF_TRAILING_RETURN_COL: reference_trailing,
    }

    if use_sessions:
        # Each series' own session boundaries (min/max timestamp per
        # session id), computed independently per series -- never compared
        # as raw integer ids across the two series (see module docstring).
        reference_frame_data[_REF_SESSION_COL] = reference_session_ids
        ref_bounds = (
            pl.DataFrame({_TS_COL: reference_timestamps, _REF_SESSION_COL: reference_session_ids})
            .group_by(_REF_SESSION_COL)
            .agg(pl.col(_TS_COL).max().alias(_REF_SESSION_END_COL))
        )
        reference_frame = pl.DataFrame(reference_frame_data).join(
            ref_bounds, on=_REF_SESSION_COL, how="left"
        )

        target_frame_data[_TARGET_SESSION_COL] = target_session_ids
        target_bounds = (
            pl.DataFrame({_TS_COL: target_timestamps, _TARGET_SESSION_COL: target_session_ids})
            .group_by(_TARGET_SESSION_COL)
            .agg(pl.col(_TS_COL).min().alias(_TARGET_SESSION_START_COL))
        )
        target_frame = pl.DataFrame(target_frame_data).join(
            target_bounds, on=_TARGET_SESSION_COL, how="left"
        )
    else:
        reference_frame = pl.DataFrame(reference_frame_data)
        target_frame = pl.DataFrame(target_frame_data)

    aligned = target_frame.join_asof(reference_frame, on=_TS_COL, strategy="backward")
    reference_aligned = aligned[_REF_TRAILING_RETURN_COL]

    if use_sessions:
        # Valid only if the matched reference observation's own session
        # hadn't already ended before the target's own session began --
        # i.e. they are (part of) the same real-world session span, not two
        # sessions separated by a boundary (e.g. Sunday-open GC vs.
        # Friday-close YM). Null (no asof match at all) is also invalid.
        ref_session_end = aligned[_REF_SESSION_END_COL]
        target_session_start = aligned[_TARGET_SESSION_START_COL]
        same_real_session = (
            ref_session_end.is_not_null()
            & target_session_start.is_not_null()
            & (ref_session_end >= target_session_start)
        )
        reference_aligned = reference_aligned.zip_with(
            same_real_session, pl.Series([None] * n, dtype=reference_aligned.dtype)
        )

    raw_divergence = target_trailing - reference_aligned

    # Strictly causal: volatility at t is estimated only from raw-divergence
    # observations strictly before t (see module docstring).
    lagged_vol = realized_volatility(raw_divergence, standardize_window).shift(1)
    safe_vol = lagged_vol.replace(0.0, None)

    return (raw_divergence / safe_vol).rename("divergence")


def _validate(prices: pl.Series, timestamps: pl.Series) -> None:
    if len(prices) != len(timestamps):
        raise ValueError(
            f"prices and timestamps must have equal length, got "
            f"{len(prices)} and {len(timestamps)}"
        )
    if not timestamps.is_sorted():
        raise ValueError("timestamps must be sorted ascending")
