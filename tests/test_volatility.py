from __future__ import annotations

import math

import numpy as np
import polars as pl
import pytest

from trading_research.features.volatility import (
    realized_volatility,
    standardized_return,
)

# Hand-computable synthetic returns series used across several tests.
RETURNS = [0.01, -0.02, 0.03, 0.01, -0.01]


def test_realized_volatility_matches_numpy_ddof1() -> None:
    returns = pl.Series("r", RETURNS)
    window = 3

    result = realized_volatility(returns, window).to_list()

    assert result[0] is None
    assert result[1] is None
    # Trailing window of 3 ending at each position, sample std (ddof=1).
    expected_2 = np.std(RETURNS[0:3], ddof=1)
    expected_3 = np.std(RETURNS[1:4], ddof=1)
    expected_4 = np.std(RETURNS[2:5], ddof=1)

    assert result[2] == pytest.approx(expected_2)
    assert result[3] == pytest.approx(expected_3)
    assert result[4] == pytest.approx(expected_4)

    # Hand-computed cross-check for position 2: mean of [0.01, -0.02, 0.03]
    # is 0.00666..., squared deviations summed and divided by (n-1)=2.
    mean = sum(RETURNS[0:3]) / 3
    var = sum((x - mean) ** 2 for x in RETURNS[0:3]) / 2
    assert result[2] == pytest.approx(math.sqrt(var))


def test_realized_volatility_preserves_length_and_alignment() -> None:
    returns = pl.Series("r", RETURNS)
    result = realized_volatility(returns, 3)
    assert len(result) == len(returns)


def test_realized_volatility_window_larger_than_series_is_all_null() -> None:
    returns = pl.Series("r", [0.01, 0.02])
    result = realized_volatility(returns, 3)
    assert result.to_list() == [None, None]
    assert len(result) == 2


def test_realized_volatility_single_element_series_is_null() -> None:
    returns = pl.Series("r", [0.01])
    result = realized_volatility(returns, 3)
    assert result.to_list() == [None]


def test_realized_volatility_rejects_window_below_two() -> None:
    returns = pl.Series("r", RETURNS)
    with pytest.raises(ValueError):
        realized_volatility(returns, 1)


def test_realized_volatility_internal_null_propagates_through_window() -> None:
    # Mirrors log_return's leading null, plus the same RETURNS sequence.
    returns = pl.Series("r", [None, *RETURNS])
    window = 3

    result = realized_volatility(returns, window).to_list()

    # Position 0: only 1 obs (the null itself) -> null (insufficient history).
    # Position 1: window is [None, 0.01] -> insufficient history -> null.
    # Position 2: window is [None, 0.01, -0.02] -> contains a null -> null,
    # even though 3 positions have elapsed, because a null sits inside the
    # trailing window (documented Polars rolling_std null-propagation
    # behavior).
    assert result[0] is None
    assert result[1] is None
    assert result[2] is None
    # Position 3: window is [0.01, -0.02, 0.03] -> no nulls -> matches the
    # non-null-prefixed case at its position 2.
    expected_3 = np.std(RETURNS[0:3], ddof=1)
    assert result[3] == pytest.approx(expected_3)


def test_standardized_return_matches_manual_division() -> None:
    returns = pl.Series("r", RETURNS)
    window = 3

    vol = realized_volatility(returns, window)
    result = standardized_return(returns, window)

    for i in range(len(RETURNS)):
        if vol[i] is None or vol[i] == 0:
            assert result[i] is None
        else:
            assert result[i] == pytest.approx(RETURNS[i] / vol[i])

    # Explicit hand-computed check for position 2: return 0.03 divided by
    # the std of [0.01, -0.02, 0.03] (ddof=1).
    expected_vol_2 = np.std(RETURNS[0:3], ddof=1)
    assert result[2] == pytest.approx(RETURNS[2] / expected_vol_2)


def test_standardized_return_is_concurrent_not_lagged() -> None:
    # standardized_return[t] must use realized_volatility computed on the
    # window ENDING AT t (i.e. including returns[t] itself), per the
    # documented "concurrent" semantics -- not a window shifted by one bar.
    returns = pl.Series("r", RETURNS)
    window = 3

    result = standardized_return(returns, window)
    concurrent_vol = realized_volatility(returns, window)
    lagged_vol = concurrent_vol.shift(1)

    idx = 4  # a position where concurrent and lagged vol differ
    assert concurrent_vol[idx] != lagged_vol[idx]
    assert result[idx] == pytest.approx(RETURNS[idx] / concurrent_vol[idx])
    # Confirm it does NOT match the lagged interpretation.
    assert result[idx] != pytest.approx(RETURNS[idx] / lagged_vol[idx])


def test_standardized_return_zero_volatility_window_is_null_not_inf() -> None:
    constant_returns = pl.Series("r", [0.0, 0.0, 0.0, 0.0])
    window = 3

    vol = realized_volatility(constant_returns, window)
    result = standardized_return(constant_returns, window)

    # Sanity: the volatility of a constant window really is zero (not null)
    # where the window is complete, so we're testing the zero-division
    # branch and not just insufficient history.
    assert vol[2] == 0.0
    assert vol[3] == 0.0

    assert result.to_list() == [None, None, None, None]
    for value in result:
        if value is not None:
            assert math.isfinite(value)


def test_standardized_return_preserves_length_and_alignment() -> None:
    returns = pl.Series("r", RETURNS)
    result = standardized_return(returns, 3)
    assert len(result) == len(returns)


def test_standardized_return_window_larger_than_series_is_all_null() -> None:
    returns = pl.Series("r", [0.01, 0.02])
    result = standardized_return(returns, 3)
    assert result.to_list() == [None, None]


def test_standardized_return_single_element_series_is_null() -> None:
    returns = pl.Series("r", [0.01])
    result = standardized_return(returns, 3)
    assert result.to_list() == [None]


def test_standardized_return_internal_null_propagates_sanely() -> None:
    # A null inside the returns series (e.g. log_return's first-element
    # null) should propagate to null outputs wherever it falls inside the
    # rolling window, and should never raise or produce inf/nan.
    returns = pl.Series("r", [None, *RETURNS])
    window = 3

    result = standardized_return(returns, window)

    assert result[0] is None
    assert result[1] is None
    assert result[2] is None  # window still contains the leading null
    # Position 3: window [0.01, -0.02, 0.03] (i.e. RETURNS[0:3]) has no
    # null -> defined value, standardizing RETURNS[2] (0.03).
    expected_vol_3 = np.std(RETURNS[0:3], ddof=1)
    assert result[3] == pytest.approx(RETURNS[2] / expected_vol_3)

    for value in result:
        if value is not None:
            assert math.isfinite(value)


def test_standardized_return_rejects_window_below_two() -> None:
    returns = pl.Series("r", RETURNS)
    with pytest.raises(ValueError):
        standardized_return(returns, 1)
