from __future__ import annotations

from datetime import datetime, timedelta, timezone

import polars as pl

from trading_research.validation.controls import random_time_control


def test_random_time_control_matches_hour_of_day_distribution():
    base = datetime(2024, 1, 1, tzinfo=timezone.utc)

    # Reference events: 3 at hour 9, 1 at hour 14.
    reference = pl.Series(
        [
            base.replace(hour=9),
            base.replace(hour=9, minute=5),
            base.replace(hour=9, minute=10),
            base.replace(hour=14),
        ]
    )

    # Available pool: plenty of timestamps at hour 9 and hour 14, plus other
    # hours that should never be selected since no reference event falls
    # there.
    available = pl.Series(
        [base.replace(hour=h, minute=m) for h in range(24) for m in (0, 15, 30, 45)]
    )

    result = random_time_control(reference, available, seed=0)

    assert len(result) == len(reference)
    hours = [ts.hour for ts in result.to_list()]
    assert sorted(hours) == [9, 9, 9, 14]


def test_random_time_control_is_deterministic_given_seed():
    base = datetime(2024, 1, 1, tzinfo=timezone.utc)
    reference = pl.Series([base.replace(hour=10), base.replace(hour=10, minute=1)])
    available = pl.Series([base + timedelta(minutes=5 * i) for i in range(200)])

    result_1 = random_time_control(reference, available, seed=42)
    result_2 = random_time_control(reference, available, seed=42)

    assert result_1.to_list() == result_2.to_list()


def test_random_time_control_different_seed_can_differ():
    base = datetime(2024, 1, 1, tzinfo=timezone.utc)
    reference = pl.Series([base.replace(hour=h) for h in range(10)])
    available = pl.Series(
        [base.replace(hour=h, minute=m) for h in range(24) for m in range(0, 60, 5)]
    )

    result_a = random_time_control(reference, available, seed=1)
    result_b = random_time_control(reference, available, seed=2)

    assert result_a.to_list() != result_b.to_list()


def test_random_time_control_empty_reference_returns_empty():
    base = datetime(2024, 1, 1, tzinfo=timezone.utc)
    reference = pl.Series([], dtype=pl.Datetime)
    available = pl.Series([base])

    result = random_time_control(reference, available, seed=0)

    assert len(result) == 0
