from __future__ import annotations

import polars as pl
import pytest

from trading_research.signals.gc_mean_reversion import (
    convergence_trigger,
    mean_reversion_conditions,
)


def test_combined_trigger_requires_both_conditions():
    divergence = pl.Series([-3.0, -3.0, -1.0, -1.0])
    rsi = pl.Series([40.0, 60.0, 40.0, 60.0])

    result = mean_reversion_conditions(
        divergence, rsi, divergence_threshold_sigma=2.0, rsi_threshold=50.0
    )

    assert result["divergence_trigger"].to_list() == [True, True, False, False]
    assert result["rsi_trigger"].to_list() == [True, False, True, False]
    assert result["combined_trigger"].to_list() == [True, False, False, False]


def test_divergence_threshold_is_inclusive_and_negative():
    # divergence_threshold_sigma=2.0 -> trigger when divergence <= -2.0.
    divergence = pl.Series([-2.0, -1.999, -2.001, 2.0])
    rsi = pl.Series([0.0, 0.0, 0.0, 0.0])

    result = mean_reversion_conditions(
        divergence, rsi, divergence_threshold_sigma=2.0, rsi_threshold=50.0
    )

    assert result["divergence_trigger"].to_list() == [True, False, True, False]


def test_null_inputs_treated_as_not_triggered():
    divergence = pl.Series([None, -3.0], dtype=pl.Float64)
    rsi = pl.Series([40.0, None], dtype=pl.Float64)

    result = mean_reversion_conditions(
        divergence, rsi, divergence_threshold_sigma=2.0, rsi_threshold=50.0
    )

    assert result["divergence_trigger"].to_list() == [False, True]
    assert result["rsi_trigger"].to_list() == [True, False]
    assert result["combined_trigger"].to_list() == [False, False]
    # No nulls anywhere in the output -- every column resolves to a bool.
    assert result.null_count().to_numpy().sum() == 0


def test_raises_on_length_mismatch():
    with pytest.raises(ValueError):
        mean_reversion_conditions(
            pl.Series([-3.0, -3.0]),
            pl.Series([40.0]),
            divergence_threshold_sigma=2.0,
            rsi_threshold=50.0,
        )


def test_raises_on_non_positive_threshold():
    with pytest.raises(ValueError):
        mean_reversion_conditions(
            pl.Series([-3.0]),
            pl.Series([40.0]),
            divergence_threshold_sigma=0.0,
            rsi_threshold=50.0,
        )


# ---------------------------------------------------------------------------
# convergence_trigger (H003)
# ---------------------------------------------------------------------------


def test_convergence_trigger_default_zero_threshold():
    # exit_threshold_sigma=0.0 -> trigger when divergence >= 0.0.
    divergence = pl.Series([-3.0, -0.001, 0.0, 0.001, 3.0])

    result = convergence_trigger(divergence, exit_threshold_sigma=0.0)

    assert result.to_list() == [False, False, True, True, True]


def test_convergence_trigger_positive_threshold_allows_partial_recovery():
    # exit_threshold_sigma=1.0 -> trigger when divergence >= -1.0 (still
    # somewhat negative counts as "converged enough").
    divergence = pl.Series([-2.0, -1.001, -1.0, -0.5, 0.0])

    result = convergence_trigger(divergence, exit_threshold_sigma=1.0)

    assert result.to_list() == [False, False, True, True, True]


def test_convergence_trigger_null_treated_as_not_converged():
    divergence = pl.Series([None, -3.0, 0.0], dtype=pl.Float64)

    result = convergence_trigger(divergence, exit_threshold_sigma=0.0)

    assert result.to_list() == [False, False, True]
    assert result.null_count() == 0


def test_convergence_trigger_raises_on_negative_exit_threshold():
    with pytest.raises(ValueError):
        convergence_trigger(pl.Series([0.0]), exit_threshold_sigma=-0.5)
