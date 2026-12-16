"""Binary outcome labels for statistical (non-event-study) modeling.

CLAUDE.md Section 10 / H006 (`docs/hypotheses.md`): the M0-M5 incremental-
information framework needs a binary target -- "did the forward return
clear a transaction-cost bar" -- rather than a raw return, so a classifier
(e.g. `statsmodels.Logit`) can be fit against it. This module has no
feature-calculation logic of its own (ADR-0004): it takes an already-
computed forward-return series (e.g. `features.returns.forward_return(...,
kind="simple")`) and thresholds it. It does not compute the forward return
itself, and it does not decide which horizon/cost to use -- both are
caller-supplied, fixed a priori per experiment (e.g.
`configs/experiments/gc_m0_logit_v001.yaml`).

Null propagation
-----------------
`forward_return` is null wherever no qualifying future observation exists
(e.g. near the end of the series) or, when computed with `session_ids`
(ADR-0007), wherever the outcome window would cross a session boundary --
an outcome that doesn't correspond to an achievable trade. This module
propagates that null through unchanged: `exceeds_cost_label` never
resolves a null forward return to `True` or `False`. This matters
specifically for H006's Test plan item 3 -- a caller that filters the
evaluation sample to rows where the label is non-null automatically
excludes exactly those bars, with no separate boundary-crossing filter
needed on the label side.
"""

from __future__ import annotations

import polars as pl


def exceeds_cost_label(forward_return: pl.Series, cost_bps: float) -> pl.Series:
    """Y_t = 1{forward_return > cost_bps / 1e4}, null-propagating.

    The comparison is strict (`>`): a forward return exactly equal to the
    cost threshold is labeled `False`, not `True` -- clearing costs by
    exactly zero margin is not treated as a qualifying win. This mirrors
    H006's own statement (`R_{GC,t+120s} > 0.5 bps`, a strict inequality),
    not a modeling convenience.

    Args:
        forward_return: a *fractional* (not bps) simple return series, e.g.
            `features.returns.forward_return(..., kind="simple")`. Null
            wherever the underlying forward-return computation was
            undefined (end of series, or a session-boundary-crossing
            window per ADR-0007).
        cost_bps: transaction-cost bar, in basis points (e.g. `0.5` for 0.5
            bps = 0.00005 fractional return). Must be >= 0 -- a negative
            cost bar is not a meaningful transaction-cost assumption.

    Returns:
        A `pl.Series` of nullable `pl.Boolean` dtype, named
        "exceeds_cost", the same length as `forward_return` and
        positionally aligned with it. Null wherever `forward_return` is
        null; otherwise `True` iff `forward_return > cost_bps / 1e4`.

    Raises:
        ValueError: if `cost_bps < 0`.
    """
    if cost_bps < 0:
        raise ValueError(f"cost_bps must be >= 0, got {cost_bps}")

    threshold = cost_bps / 1e4
    return (forward_return > threshold).rename("exceeds_cost")
