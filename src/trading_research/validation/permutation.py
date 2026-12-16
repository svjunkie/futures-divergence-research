"""Signal-permutation falsification test (CLAUDE.md Section 11 / docs/methodology.md
Section 3 / docs/hypotheses.md H001 falsification backlog).

This module builds an empirical **permutation null distribution** for an
event set's mean forward return, by repeatedly drawing hour-of-day-matched
random-time-control samples (`validation.controls.random_time_control`) --
same size and hour-of-day distribution as a reference event set -- and
computing each draw's mean forward return at each horizon. This is many
independent draws of exactly the same "group (e)" methodology
`notebooks/04_rsi_event_study_sessions.ipynb` (EXP-002) already reports
once, at a single seed. Repeating it many times characterizes the natural
sampling variability of that control methodology itself, which is a direct
stress test of the CI-optimism caveat already flagged in
`backtest.metrics.event_study_summary`'s docstring (the first-pass normal-
approximation CI treats events as IID, which is likely too narrow).

Deliberate scope limitation (EXP-006, worth stating explicitly per CLAUDE.md
Section 2.7): this reuses the *existing* hour-of-day-matched random-time-
control methodology rather than a fully unconstrained shuffle, so the null
distribution this module builds is an apples-to-apples multiple-draws
version of the control EXP-002 already reports once (group (e)), not a
test of whether the divergence/RSI trigger condition itself carries
information beyond time-of-day -- that question is already addressed by
the existing single random-time-control group and by the divergence-only/
RSI-only groups. This module specifically answers a narrower question:
is EXP-002's reported combined-group mean return distinguishable from the
sampling variability of the control methodology itself, or could a
same-size, same-hour-of-day-distribution random draw plausibly produce a
mean return at least that large purely by chance?

Performance note: `backtest.metrics.event_study_summary` recomputes
`forward_return` over the full underlying series and does an O(n_events)
MFE/MAE scan on every call -- neither is needed here (only the per-draw
mean return), and calling it once per permutation draw per horizon would be
far too slow for `n_permutations` in the hundreds. This module instead
takes an already-computed `forward_return` array per horizon (computed
once, by the caller, exactly as `event_study_summary` computes it
internally) and does cheap numpy indexing per draw.

A second, separate performance note specific to this module:
`random_time_control` itself does an O(len(available_timestamps)) Python-
level bucketing pass on every call (it buckets the *entire* available pool
by hour-of-day before sampling), and a draw's sampled timestamps do not
depend on horizon at all -- only on `(reference_event_timestamps,
available_timestamps, seed)`. So this function draws each permutation
**once per draw index**, not once per `(draw, horizon)` pair: for draw `i`
it calls `random_time_control(..., seed=seed + i)` a single time, looks up
that one set of positions once, and reuses those same positions to index
into every horizon's precomputed array. This keeps the total number of
`random_time_control` calls at `n_permutations` (e.g. 200) rather than
`n_permutations * len(precomputed_forward_returns_by_horizon)` (e.g. 1200
for 6 horizons) -- a ~6x reduction against a multi-million-row
`available_timestamps` pool, with no change to the resulting values (the
per-horizon draw for a given `i` is identical either way, since the seed is
the same).
"""

from __future__ import annotations

import numpy as np
import polars as pl

from trading_research.validation.controls import random_time_control

_PERCENTILES = (50, 90, 95, 99)


def permutation_null_summary(
    reference_event_timestamps: pl.Series,
    available_timestamps: pl.Series,
    precomputed_forward_returns_by_horizon: dict[int, np.ndarray],
    all_timestamps_for_lookup: pl.Series,
    observed_mean_by_horizon: dict[int, float] | None = None,
    n_permutations: int = 200,
    seed: int = 0,
) -> pl.DataFrame:
    """Empirical permutation-null distribution of mean forward return, per horizon.

    For each horizon `h` in `precomputed_forward_returns_by_horizon`, draws
    `n_permutations` independent hour-of-day-matched random-time-control
    samples (`validation.controls.random_time_control`, called once per
    draw at seed `seed + i` for `i` in `range(n_permutations)` -- a
    different, but individually deterministic, seed per draw), each the
    same size and hour-of-day distribution as `reference_event_timestamps`.
    For each draw, looks up its timestamps' positions in
    `all_timestamps_for_lookup` (via `.search_sorted(..., side="left")`,
    the same lookup `backtest.metrics.event_study_summary` uses internally)
    and gathers the precomputed forward-return array at those positions --
    no return calculation or full-series recomputation happens in this
    function.

    A draw timestamp whose looked-up forward return is null/NaN (e.g. it
    fell too close to the end of the series or its own outcome window
    crossed a session boundary -- see `features.returns.forward_return`'s
    `session_ids` parameter) is excluded from that draw's mean, matching
    `event_study_summary`'s own null-handling. A draw with zero valid
    observations contributes NaN for that draw and is excluded from the
    across-draw statistics below (`n_valid_draws` reports how many of the
    `n_permutations` draws contributed).

    Args:
        reference_event_timestamps: the event set whose hour-of-day
            distribution and sample size the permutation draws are matched
            to (e.g. EXP-002's combined divergence+RSI event timestamps).
        available_timestamps: the pool `random_time_control` samples from
            (e.g. all GC timestamps in the development sample). In the
            typical case this is the same series as
            `all_timestamps_for_lookup`; they are kept as separate
            parameters because `random_time_control`'s sampling pool and
            the forward-return lookup base are conceptually distinct roles,
            even though they are usually the same object in practice.
        precomputed_forward_returns_by_horizon: `{horizon_seconds: array}`,
            one already-computed forward-return numpy array per horizon
            (e.g. `features.returns.forward_return(...).to_numpy()`),
            positionally aligned with `all_timestamps_for_lookup` (same
            length, same order). Computed once per horizon by the caller,
            not recomputed here.
        all_timestamps_for_lookup: the full timestamp series each
            precomputed forward-return array is positionally aligned to.
            Must be sorted ascending.
        observed_mean_by_horizon: optional `{horizon_seconds: mean_return}`
            -- the real (non-permuted) event set's observed mean forward
            return at each horizon (e.g. from a fresh
            `backtest.metrics.event_study_summary` call on the actual
            combined-condition event set). When provided, an empirical
            one-sided p-value is added per horizon: the fraction of valid
            permutation draws whose mean return is `>=` the observed mean
            (H001's claim is directional -- higher forward return -- so
            this is a one-sided test, not two-sided).
        n_permutations: number of permutation draws per horizon. Fixed
            before inspecting any result (not tuned to produce a
            particular p-value) -- see the calling notebook for the
            specific value used and that discipline note.
        seed: base RNG seed. Draw `i` (0-indexed) uses
            `random_time_control(..., seed=seed + i)`, so the full set of
            draws for a given `(reference_event_timestamps,
            available_timestamps, seed, n_permutations)` is fully
            deterministic and reproducible.

    Returns:
        A `pl.DataFrame` with one row per horizon (in
        `precomputed_forward_returns_by_horizon`'s key order) and columns:
        `horizon_seconds`, `n_permutations`, `n_valid_draws`, `n_per_draw`
        (= `len(reference_event_timestamps)`), `null_mean`, `null_std`,
        `null_p50`, `null_p90`, `null_p95`, `null_p99`, `draws` (a
        `List[Float64]` column holding all `n_permutations` per-draw mean
        returns, NaN for any invalid draw -- kept for downstream
        inspection/plotting, e.g. a null histogram with the observed value
        marked). If `observed_mean_by_horizon` is given, also adds
        `observed_mean` and `p_value` (NaN if that horizon has no entry in
        `observed_mean_by_horizon` or has zero valid draws).

    Raises:
        ValueError: if `n_permutations <= 0`, if `all_timestamps_for_lookup`
            is not sorted ascending, or if any array in
            `precomputed_forward_returns_by_horizon` has a length different
            from `all_timestamps_for_lookup`.
    """
    if n_permutations <= 0:
        raise ValueError(f"n_permutations must be > 0, got {n_permutations}")
    if not all_timestamps_for_lookup.is_sorted():
        raise ValueError("all_timestamps_for_lookup must be sorted ascending")

    n_lookup = len(all_timestamps_for_lookup)
    for horizon, fwd in precomputed_forward_returns_by_horizon.items():
        if len(fwd) != n_lookup:
            raise ValueError(
                f"precomputed_forward_returns_by_horizon[{horizon}] has length "
                f"{len(fwd)}, expected {n_lookup} (len(all_timestamps_for_lookup))"
            )

    n_per_draw = len(reference_event_timestamps)
    horizons = list(precomputed_forward_returns_by_horizon.keys())
    fwd_arrays = {
        h: np.asarray(precomputed_forward_returns_by_horizon[h], dtype=np.float64)
        for h in horizons
    }

    # draw_means_by_horizon[h][i] = mean forward return of permutation draw i
    # at horizon h. Filled one draw index at a time below -- see the
    # "second performance note" in the module docstring for why the outer
    # loop is over draws, not horizons.
    draw_means_by_horizon = {h: np.full(n_permutations, np.nan, dtype=np.float64) for h in horizons}

    for i in range(n_permutations):
        draw_timestamps = random_time_control(
            reference_event_timestamps, available_timestamps, seed=seed + i
        )
        if len(draw_timestamps) == 0:
            continue
        positions = all_timestamps_for_lookup.search_sorted(
            draw_timestamps, side="left"
        ).to_numpy()

        for h in horizons:
            values = fwd_arrays[h][positions]
            valid = ~np.isnan(values)
            if valid.any():
                draw_means_by_horizon[h][i] = float(np.mean(values[valid]))

    rows: list[dict] = []
    for horizon in horizons:
        draw_means = draw_means_by_horizon[horizon]
        valid_draws = draw_means[~np.isnan(draw_means)]
        n_valid = int(valid_draws.size)

        row = {
            "horizon_seconds": horizon,
            "n_permutations": n_permutations,
            "n_valid_draws": n_valid,
            "n_per_draw": n_per_draw,
            "null_mean": float(np.mean(valid_draws)) if n_valid else float("nan"),
            "null_std": float(np.std(valid_draws, ddof=1)) if n_valid > 1 else float("nan"),
            **{
                f"null_p{q}": float(np.percentile(valid_draws, q)) if n_valid else float("nan")
                for q in _PERCENTILES
            },
            "draws": draw_means.tolist(),
        }

        if observed_mean_by_horizon is not None:
            observed = observed_mean_by_horizon.get(horizon)
            row["observed_mean"] = float(observed) if observed is not None else float("nan")
            if observed is not None and n_valid:
                row["p_value"] = float(np.mean(valid_draws >= observed))
            else:
                row["p_value"] = float("nan")

        rows.append(row)

    return pl.DataFrame(rows)
