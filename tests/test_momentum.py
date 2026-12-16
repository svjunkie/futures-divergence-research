"""Tests for `trading_research.features.momentum.rsi`.

RSI is bar-sequence based, not time based (see module docstring in
`src/trading_research/features/momentum.py`) — it has no timestamp
parameter, so there is nothing gap-aware to test beyond confirming the
function only ever looks at row order/values.
"""

from __future__ import annotations

import polars as pl
import pytest

from trading_research.features.momentum import rsi


def test_rsi_hand_computed_period_3() -> None:
    """Small period=3 example, hand-computed via Wilder's recursion.

    prices = [1, 2, 3, 4, 3, 2, 3, 4]
    changes (idx: prices[idx] - prices[idx-1]):
      idx1: +1 (gain 1, loss 0)
      idx2: +1 (gain 1, loss 0)
      idx3: +1 (gain 1, loss 0)
      idx4: -1 (gain 0, loss 1)
      idx5: -1 (gain 0, loss 1)
      idx6: +1 (gain 1, loss 0)
      idx7: +1 (gain 1, loss 0)

    Seed (simple mean of first `period`=3 changes, i.e. idx1..idx3):
      avg_gain = mean(1, 1, 1) = 1
      avg_loss = mean(0, 0, 0) = 0
      -> RSI[3] = 100 (avg_loss == 0, avg_gain != 0)

    Wilder recursion avg_t = (avg_{t-1} * (period-1) + x_t) / period,
    period=3:

      idx4: avg_gain = (1*2 + 0)/3 = 2/3;   avg_loss = (0*2 + 1)/3 = 1/3
            RS = 2 -> RSI[4] = 100 - 100/3 = 66.666...7

      idx5: avg_gain = (2/3*2 + 0)/3 = 4/9; avg_loss = (1/3*2 + 1)/3 = 5/9
            RS = 4/5 = 0.8 -> RSI[5] = 100 - 100/1.8 = 44.444...4

      idx6: avg_gain = (4/9*2 + 1)/3 = 17/27; avg_loss = (5/9*2 + 0)/3 = 10/27
            RS = 1.7 -> RSI[6] = 100 - 100/2.7 = 62.962962...963

      idx7: avg_gain = (17/27*2 + 1)/3 = 61/81; avg_loss = (10/27*2 + 0)/3 = 20/81
            RS = 3.05 -> RSI[7] = 100 - 100/4.05 = 75.308641...975

    indices 0, 1, 2 are null (insufficient history for period=3).
    """
    prices = pl.Series([1, 2, 3, 4, 3, 2, 3, 4], dtype=pl.Float64)
    result = rsi(prices, period=3).to_list()

    assert len(result) == len(prices)
    assert result[0] is None
    assert result[1] is None
    assert result[2] is None
    assert result[3] == pytest.approx(100.0, abs=1e-6)
    assert result[4] == pytest.approx(200 / 3, abs=1e-6)
    assert result[5] == pytest.approx(400 / 9, abs=1e-6)
    assert result[6] == pytest.approx(1700 / 27, abs=1e-6)
    assert result[7] == pytest.approx(6100 / 81, abs=1e-6)


def test_rsi_all_gains_hits_100() -> None:
    """Monotonically increasing prices: every change is a gain, avg_loss
    stays 0 throughout -> RSI == 100 for every non-null value.

    Also exercises the "series exactly period + 1 long" boundary: with
    period=14 and 15 prices, exactly one non-null value should exist.
    """
    period = 14
    prices = pl.Series([float(i) for i in range(1, period + 2)])  # length 15
    result = rsi(prices, period=period).to_list()

    assert len(result) == len(prices) == period + 1
    non_null = [v for v in result if v is not None]
    assert len(non_null) == 1
    assert non_null[0] == pytest.approx(100.0, abs=1e-9)
    assert result[:period] == [None] * period


def test_rsi_all_losses_hits_0() -> None:
    """Monotonically decreasing prices: every change is a loss, avg_gain
    stays 0 throughout -> RSI == 0 for every non-null value."""
    period = 14
    prices = pl.Series([float(i) for i in range(period + 5, period + 5 - 20, -1)])
    result = rsi(prices, period=period).to_list()

    non_null = [v for v in result if v is not None]
    assert len(non_null) > 0
    for v in non_null:
        assert v == pytest.approx(0.0, abs=1e-9)


def test_rsi_constant_prices_is_50() -> None:
    """No movement at all -> avg_gain == avg_loss == 0 -> RSI = 50 by the
    documented convention (not 100, not undefined)."""
    period = 14
    prices = pl.Series([100.0] * 20)
    result = rsi(prices, period=period).to_list()

    non_null = [v for v in result if v is not None]
    assert len(non_null) == 20 - period
    for v in non_null:
        assert v == pytest.approx(50.0, abs=1e-9)


def test_rsi_shorter_than_period_is_all_null() -> None:
    period = 14
    prices = pl.Series([float(i) for i in range(10)])  # length 10 < period
    result = rsi(prices, period=period).to_list()

    assert len(result) == 10
    assert all(v is None for v in result)


def test_rsi_length_exactly_period_is_all_null() -> None:
    """Exactly `period` prices gives only `period - 1` changes — still
    insufficient to seed the first average (need `period` changes, i.e.
    `period + 1` prices)."""
    period = 14
    prices = pl.Series([float(i) for i in range(period)])  # length == period
    result = rsi(prices, period=period).to_list()

    assert len(result) == period
    assert all(v is None for v in result)


def test_rsi_preserves_length_and_alignment() -> None:
    period = 5
    prices = pl.Series([10.0, 11.0, 9.0, 12.0, 12.0, 8.0, 15.0, 15.5, 14.0, 20.0])
    result = rsi(prices, period=period)

    assert len(result) == len(prices)
    assert result.dtype == pl.Float64
    # first `period` entries are null regardless of values that follow
    assert result.to_list()[:period] == [None] * period
    assert result.to_list()[period] is not None


def test_rsi_is_row_based_not_time_based() -> None:
    """RSI has no timestamp parameter — it only ever sees row order and
    values. Two price sequences that are identical row-for-row produce
    identical RSI regardless of what real elapsed time each row is
    conceptually meant to represent (e.g. bars at :00,:01,:02,:04,:05 with
    a gap at :03 vs. a hypothetical evenly-spaced :00-:04 tape carrying the
    same five prices) — the function has no way to distinguish the two, by
    design (see module docstring: bar-sequence based, not time based)."""
    period = 3
    same_prices = [1.0, 2.0, 3.0, 4.0, 3.0, 2.0, 3.0, 4.0]

    gappy = pl.Series(same_prices)  # imagine these landed at :00,:01,:02,:04,:05,...
    regular = pl.Series(same_prices)  # imagine these landed at :00,:01,:02,:03,:04,...

    assert rsi(gappy, period=period).to_list() == rsi(regular, period=period).to_list()


def test_rsi_invalid_period_raises() -> None:
    prices = pl.Series([1.0, 2.0, 3.0])
    with pytest.raises(ValueError):
        rsi(prices, period=0)
