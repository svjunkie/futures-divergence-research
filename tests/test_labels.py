from __future__ import annotations

import polars as pl
import pytest

from trading_research.backtest.labels import exceeds_cost_label

# ---------------------------------------------------------------------------
# Basic true/false classification.
# ---------------------------------------------------------------------------


def test_basic_true_false_classification():
    # cost_bps=1.0 -> threshold = 0.0001 fractional return.
    forward_return = pl.Series([0.0002, 0.00005, -0.0003, 0.0, 0.0001])

    result = exceeds_cost_label(forward_return, cost_bps=1.0)

    assert result.name == "exceeds_cost"
    assert result.to_list() == [True, False, False, False, False]


# ---------------------------------------------------------------------------
# Boundary: forward_return exactly equal to the threshold is False (strict
# ">", not ">=") -- clearing costs by exactly zero margin is not a win.
# ---------------------------------------------------------------------------


def test_boundary_exactly_equal_to_threshold_is_false():
    forward_return = pl.Series([0.00005])  # exactly 0.5 bps

    result = exceeds_cost_label(forward_return, cost_bps=0.5)

    assert result.to_list() == [False]


def test_just_above_threshold_is_true():
    forward_return = pl.Series([0.00005 + 1e-9])  # a hair above 0.5 bps

    result = exceeds_cost_label(forward_return, cost_bps=0.5)

    assert result.to_list() == [True]


# ---------------------------------------------------------------------------
# Null propagation: null forward_return -> null label, never resolved to
# True/False.
# ---------------------------------------------------------------------------


def test_null_forward_return_propagates_to_null_label():
    forward_return = pl.Series([0.001, None, -0.001, None], dtype=pl.Float64)

    result = exceeds_cost_label(forward_return, cost_bps=0.5)

    assert result.to_list() == [True, None, False, None]
    assert result.null_count() == 2


def test_all_null_forward_return_gives_all_null_labels():
    forward_return = pl.Series([None, None, None], dtype=pl.Float64)

    result = exceeds_cost_label(forward_return, cost_bps=0.5)

    assert result.null_count() == 3
    assert result.to_list() == [None, None, None]


# ---------------------------------------------------------------------------
# Output properties: length/alignment preserved, nullable Boolean dtype.
# ---------------------------------------------------------------------------


def test_output_length_and_dtype():
    forward_return = pl.Series([0.001, -0.001, None])

    result = exceeds_cost_label(forward_return, cost_bps=0.5)

    assert len(result) == len(forward_return)
    assert result.dtype == pl.Boolean


def test_zero_cost_bps_is_allowed():
    forward_return = pl.Series([0.0, 0.0001, -0.0001])

    result = exceeds_cost_label(forward_return, cost_bps=0.0)

    # threshold = 0.0 -> strictly positive returns are True.
    assert result.to_list() == [False, True, False]


# ---------------------------------------------------------------------------
# Validation: cost_bps < 0 raises.
# ---------------------------------------------------------------------------


def test_negative_cost_bps_raises():
    with pytest.raises(ValueError):
        exceeds_cost_label(pl.Series([0.001]), cost_bps=-0.5)
