# Methodology

This is the living reference for how research is actually conducted in this
project. It crystallizes CLAUDE.md Sections 9–11 into a checklist; CLAUDE.md
remains authoritative if the two ever disagree (see Section 14: Authority
Hierarchy).

## 1. Order of operations (ADR-0005)

1. Event study
2. Conditional return analysis
3. Controls and falsification tests
4. Simple statistical models (e.g. logistic regression, M0 → M5)
5. Realistic execution simulation
6. Strategy optimization

Do not skip ahead to a parameter search over entries/exits/stops/thresholds.

## 2. Event study protocol

For a qualifying event at time \(t\), compute forward GC return at horizons
{10, 30, 60, 120, 180, 300}s. For each horizon report:

- number of *independent* events (after deduplication/cooldown)
- mean return, median return
- win probability
- standard deviation, confidence interval
- maximum favorable excursion (MFE), maximum adverse excursion (MAE)
- relevant return quantiles

Prevent a persistent condition (e.g. divergence staying below threshold for
30s) from being counted as many independent events: use threshold crossings
and/or an explicit cooldown period between events.

Compare at minimum: all timestamps, RSI-only, divergence-only,
divergence+RSI, random-time control.

## 3. Falsification tests (run before treating any result as credible)

- **Random-time control** — timestamps matched to the signal's time-of-day
  distribution.
- **RSI-only control** — does divergence add anything beyond RSI alone?
- **Divergence-only control** — does RSI add anything beyond divergence alone?
- **YM vs. cash DJI** — does the effect depend on characteristics of the
  published cash index rather than a tradable futures market?
- **Time-of-day** — is the result concentrated in particular sessions?
- **News/event windows** — separate scheduled macro releases from ordinary
  trading.
- **Signal permutation** — shuffle timestamps/labels where appropriate.
- **Regime tests** — high vs. low volatility, liquidity, volume.
- **Out-of-sample replication** — a result found in development data must
  survive untouched chronological data before being treated as credible.

## 4. Incremental-information framework

Once event-study infrastructure works, use simple, interpretable models
(start with logistic regression) to test whether additional signal families
add incremental predictive information beyond the baseline:

```
M0 = divergence + RSI
M1 = M0 + order-flow imbalance
M2 = M1 + liquidity
M3 = M2 + volatility regime
M4 = M3 + rates + USD
M5 = M4 + time/event context
```

Target: \(Y_t = 1\{R_{GC,t+h} > \text{TransactionCosts}\}\).

Evaluate with out-of-sample log loss, Brier score, calibration, likelihood
improvement, coefficient stability, and economic expected value. Higher
classification accuracy alone is not sufficient evidence of a useful signal.

## 5. Validation rules

- No random train/test splits for this kind of time-series data — prefer
  chronological or walk-forward evaluation.
- Resample whole trading days rather than treating correlated intra-day
  observations as IID.
- Watch for: lookahead bias, future-derived contract selection, overlapping
  event inflation, survivorship bias, data snooping, parameter overfitting,
  train/test contamination, timestamp misalignment, asynchronous market
  observations.

## 6. Separating prediction from trading

Always distinguish \(E[R \mid \text{Signal}]\) (theoretical mid-price return)
from \(E[P\&L \mid \text{Signal}, \text{Execution}]\) (net return after
spread, commissions, latency, slippage). Report both, separately.

## 7. Bar for a credible result (Section 17)

A result is not "done" because it produced a good-looking backtest. It should
survive:

- Does it work on unseen periods?
- Does it work after realistic execution?
- Is it driven by a handful of unusual days?
- Is it merely an RSI effect? Merely an equity-market effect?
- Does it disappear around contract rolls?
- Does it disappear when DJI replaces YM?
- Does it depend on hindsight-selected parameters?
- Does it survive a pessimistic slippage assumption?
- Can the rule be specified precisely enough that two independent
  implementations produce substantially the same trades?

A negative finding — the idea does not survive — is a successful outcome of
this process, not a failure of it.
