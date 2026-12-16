from __future__ import annotations

import math

import numpy as np
import polars as pl
import pytest

from trading_research.features.cross_asset import cross_asset_residual


def _prices_from_log_returns(start_price: float, returns: list[float | None]) -> list[float]:
    """Reconstruct a price path from a leading price and per-step log
    returns (`returns[0]` must be `None` -- there is no return into the
    first observation)."""
    assert returns[0] is None
    prices = [start_price]
    for r in returns[1:]:
        prices.append(prices[-1] * math.exp(r))
    return prices


# ---------------------------------------------------------------------------
# Happy path: two sessions, one reference series ("REF"), noiseless linear
# relationships within each session (chosen deliberately different between
# session 0 and session 1) so the fitted OLS beta and the out-of-sample
# residual are both exactly known, independent of `cross_asset_residual`'s
# own implementation.
# ---------------------------------------------------------------------------

_N_PER_SESSION = 60  # 59 valid (non-null) trailing-return rows per session,
# comfortably above the 20*(k+1)=40 minimum-sample floor for k=1 regressor.


def _build_two_session_case():
    # Session 0: target_return = 2.0 * ref_return + 0.0005 (noiseless) for
    # every valid row -- OLS recovers this beta exactly regardless of n.
    ref_returns_0: list[float | None] = [None] + [0.0001 * i for i in range(1, _N_PER_SESSION)]
    target_returns_0: list[float | None] = [None] + [
        2.0 * r + 0.0005 for r in ref_returns_0[1:]
    ]

    # Session 1: a *different* noiseless relationship (slope 3.0, intercept
    # 0.01) -- session 0's fitted beta [0.0005, 2.0] will NOT match session
    # 1's own data, so the out-of-sample residual is a known, nonzero
    # quantity: residual_i = (0.01 - 0.0005) + (3.0 - 2.0) * ref_returns_1[i]
    ref_returns_1: list[float | None] = [None] + [0.0002 * i for i in range(1, _N_PER_SESSION)]
    target_returns_1: list[float | None] = [None] + [
        3.0 * r + 0.01 for r in ref_returns_1[1:]
    ]

    target_ts = pl.Series(list(range(_N_PER_SESSION)) + list(range(1000, 1000 + _N_PER_SESSION)))
    ref_ts = target_ts  # synchronized, no cross-series alignment complexity to account for

    target_prices = pl.Series(
        _prices_from_log_returns(100.0, target_returns_0)
        + _prices_from_log_returns(100.0, target_returns_1)
    )
    ref_prices = pl.Series(
        _prices_from_log_returns(50.0, ref_returns_0) + _prices_from_log_returns(50.0, ref_returns_1)
    )
    session_ids = pl.Series(
        [0] * _N_PER_SESSION + [1] * _N_PER_SESSION, dtype=pl.Int64
    )

    return target_ts, target_prices, ref_ts, ref_prices, session_ids, ref_returns_1


def test_cross_asset_residual_matches_manual_ols_out_of_sample():
    target_ts, target_prices, ref_ts, ref_prices, session_ids, ref_returns_1 = _build_two_session_case()

    result = cross_asset_residual(
        target_prices,
        target_ts,
        session_ids,
        reference_prices={"REF": ref_prices},
        reference_timestamps={"REF": ref_ts},
        reference_session_ids={"REF": session_ids},
        return_lookback_seconds=1,
        regression_window_sessions=1,
        standardize_window=5,
    ).to_list()

    # Session 0 has no trailing window (regression_window_sessions=1) --
    # entirely null, regardless of the session's own noiseless relationship.
    assert all(v is None for v in result[:_N_PER_SESSION])

    # Session 1, row 0 is null (no 1-second anchor within the session), and
    # the first `standardize_window` valid rows are null (standardization
    # warm-up) -- check a row well past both warm-ups. Row local index 10
    # within session 1 (global index 60 + 10 = 70).
    i = 10
    global_idx = _N_PER_SESSION + i
    expected_raw_residual = 0.0095 + ref_returns_1[i]

    # Independently recompute the causal standardizing volatility: sample
    # std (ddof=1) of the 5 raw residuals strictly before this row.
    trailing_raw = [0.0095 + ref_returns_1[j] for j in range(i - 5, i)]
    expected_std = float(np.std(trailing_raw, ddof=1))
    expected = expected_raw_residual / expected_std

    assert result[global_idx] == pytest.approx(expected, rel=1e-9)


def test_cross_asset_residual_output_length_matches_target():
    target_ts, target_prices, ref_ts, ref_prices, session_ids, _ = _build_two_session_case()
    result = cross_asset_residual(
        target_prices,
        target_ts,
        session_ids,
        reference_prices={"REF": ref_prices},
        reference_timestamps={"REF": ref_ts},
        reference_session_ids={"REF": session_ids},
        return_lookback_seconds=1,
        regression_window_sessions=1,
        standardize_window=5,
    )
    assert len(result) == len(target_prices)
    assert result.name == "cross_asset_residual"


def test_cross_asset_residual_empty_input():
    empty = pl.Series([], dtype=pl.Float64)
    empty_ts = pl.Series([], dtype=pl.Int64)
    empty_session = pl.Series([], dtype=pl.Int64)
    result = cross_asset_residual(
        empty,
        empty_ts,
        empty_session,
        reference_prices={"REF": empty},
        reference_timestamps={"REF": empty_ts},
        reference_session_ids={"REF": empty_session},
        return_lookback_seconds=1,
        regression_window_sessions=1,
        standardize_window=5,
    )
    assert len(result) == 0


def test_cross_asset_residual_null_entirely_below_min_sample_floor():
    # Only 5 valid rows per session (k=1 -> floor is 20*2=40) -- every
    # session fails the minimum-sample floor, so the whole result is null
    # even past the regression_window_sessions warm-up.
    n_per_session = 6  # 5 valid trailing-return rows
    ref_returns_0 = [None] + [0.0001 * i for i in range(1, n_per_session)]
    target_returns_0 = [None] + [2.0 * r + 0.0005 for r in ref_returns_0[1:]]
    ref_returns_1 = [None] + [0.0002 * i for i in range(1, n_per_session)]
    target_returns_1 = [None] + [3.0 * r + 0.01 for r in ref_returns_1[1:]]

    target_ts = pl.Series(list(range(n_per_session)) + list(range(1000, 1000 + n_per_session)))
    target_prices = pl.Series(
        _prices_from_log_returns(100.0, target_returns_0)
        + _prices_from_log_returns(100.0, target_returns_1)
    )
    ref_prices = pl.Series(
        _prices_from_log_returns(50.0, ref_returns_0) + _prices_from_log_returns(50.0, ref_returns_1)
    )
    session_ids = pl.Series([0] * n_per_session + [1] * n_per_session, dtype=pl.Int64)

    result = cross_asset_residual(
        target_prices,
        target_ts,
        session_ids,
        reference_prices={"REF": ref_prices},
        reference_timestamps={"REF": target_ts},
        reference_session_ids={"REF": session_ids},
        return_lookback_seconds=1,
        regression_window_sessions=1,
        standardize_window=2,
    ).to_list()

    assert all(v is None for v in result)


def test_cross_asset_residual_null_when_reference_session_ends_before_target_session_starts():
    # Target session 1 (ts 1000..1009) has no reference activity in a
    # session that overlaps it in time -- the reference's only sessions are
    # session 0 (ts 0..9, ends at 9) and a session far in the past relative
    # to target session 1. The asof-backward match would otherwise find a
    # stale reference row from session 0; the session-boundary check must
    # null it instead (same rule as divergence.py).
    target_ts = pl.Series(list(range(10)) + list(range(1000, 1010)))
    target_session_ids = pl.Series([0] * 10 + [1] * 10, dtype=pl.Int64)
    target_prices = pl.Series(
        _prices_from_log_returns(100.0, [None] + [0.001] * 9)
        + _prices_from_log_returns(100.0, [None] + [0.001] * 9)
    )

    # Reference series only has session 0 (ts 0..9) -- nothing anywhere
    # near target session 1's timestamps.
    ref_ts = pl.Series(list(range(10)))
    ref_session_ids = pl.Series([0] * 10, dtype=pl.Int64)
    ref_returns = [None] + [0.0005] * 9
    ref_prices = pl.Series(_prices_from_log_returns(50.0, ref_returns))

    result = cross_asset_residual(
        target_prices,
        target_ts,
        target_session_ids,
        reference_prices={"REF": ref_prices},
        reference_timestamps={"REF": ref_ts},
        reference_session_ids={"REF": ref_session_ids},
        return_lookback_seconds=1,
        regression_window_sessions=1,
        standardize_window=2,
    ).to_list()

    # All of target session 1 must be null: the reference has no session
    # overlapping it, so no regressor is ever available there.
    assert all(v is None for v in result[10:])


def test_cross_asset_residual_raises_on_length_mismatch():
    ts = pl.Series([0, 1, 2])
    prices = pl.Series([1.0, 2.0, 3.0])
    session = pl.Series([0, 0, 0], dtype=pl.Int64)
    with pytest.raises(ValueError):
        cross_asset_residual(
            prices,
            ts,
            pl.Series([0, 0], dtype=pl.Int64),  # wrong length
            reference_prices={"REF": prices},
            reference_timestamps={"REF": ts},
            reference_session_ids={"REF": session},
            return_lookback_seconds=1,
            regression_window_sessions=1,
            standardize_window=2,
        )


def test_cross_asset_residual_raises_on_empty_reference_prices():
    ts = pl.Series([0, 1, 2])
    prices = pl.Series([1.0, 2.0, 3.0])
    session = pl.Series([0, 0, 0], dtype=pl.Int64)
    with pytest.raises(ValueError):
        cross_asset_residual(
            prices,
            ts,
            session,
            reference_prices={},
            reference_timestamps={},
            reference_session_ids={},
            return_lookback_seconds=1,
            regression_window_sessions=1,
            standardize_window=2,
        )


def test_cross_asset_residual_raises_on_reference_key_mismatch():
    ts = pl.Series([0, 1, 2])
    prices = pl.Series([1.0, 2.0, 3.0])
    session = pl.Series([0, 0, 0], dtype=pl.Int64)
    with pytest.raises(ValueError):
        cross_asset_residual(
            prices,
            ts,
            session,
            reference_prices={"REF": prices},
            reference_timestamps={"OTHER": ts},  # mismatched key
            reference_session_ids={"REF": session},
            return_lookback_seconds=1,
            regression_window_sessions=1,
            standardize_window=2,
        )


@pytest.mark.parametrize(
    "kwargs",
    [
        {"return_lookback_seconds": 0},
        {"regression_window_sessions": 0},
    ],
)
def test_cross_asset_residual_raises_on_invalid_params(kwargs):
    ts = pl.Series([0, 1, 2])
    prices = pl.Series([1.0, 2.0, 3.0])
    session = pl.Series([0, 0, 0], dtype=pl.Int64)
    base_kwargs = {
        "return_lookback_seconds": 1,
        "regression_window_sessions": 1,
        "standardize_window": 2,
    }
    base_kwargs.update(kwargs)
    with pytest.raises(ValueError):
        cross_asset_residual(
            prices,
            ts,
            session,
            reference_prices={"REF": prices},
            reference_timestamps={"REF": ts},
            reference_session_ids={"REF": session},
            **base_kwargs,
        )
