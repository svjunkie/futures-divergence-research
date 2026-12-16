# CLAUDE.md

## Project Overview

This repository is a research environment for testing short-horizon futures trading hypotheses with reproducible, statistically defensible methods.

The initial research question is whether short-term divergences between gold futures and equity-index futures contain predictive information about subsequent gold returns, particularly when combined with momentum, market-microstructure, liquidity, volatility, and macro-market signals.

The immediate hypothesis originates from a trading methodology that appears to use:

- COMEX Gold futures (`GC`)
- Dow futures or the Dow Jones Industrial Average as a reference market
- 1-second observations
- Relative Strength Index (RSI)
- Holding periods of tens to hundreds of seconds
- A small number of selected trades per day

The project is **not intended to assume that this methodology works**. Its purpose is to determine whether the underlying effects are measurable, reproducible, economically meaningful, and tradable after realistic costs.

The larger goal is to build a lightweight but rigorous research framework that can test additional trading hypotheses without accumulating hidden lookahead bias, overfitting, unreproducible notebooks, or undocumented discretionary assumptions.

---

# 1. Research Goals

## 1.1 Primary goal

Determine whether short-horizon relative movements between gold and related markets predict subsequent gold price movement.

The initial formulation is approximately:

\[
P(R_{GC,t+h}>0 \mid D_t, RSI_t)
\]

where:

- \(R_{GC,t+h}\) is the future return of gold over horizon \(h\)
- \(D_t\) measures the divergence between GC and an equity reference such as YM
- \(RSI_t\) captures recent GC momentum

Initial candidate horizons include:

- 10 seconds
- 30 seconds
- 60 seconds
- 120 seconds
- 180 seconds
- 300 seconds

The first objective is **not to maximize trading P&L**. It is to determine whether a statistically and economically meaningful conditional effect exists.

---

## 1.2 Secondary goal

Determine which additional signals contribute **incremental predictive information** beyond divergence and RSI.

Candidate signal families include:

### Market microstructure

- order-flow imbalance
- bid/ask depth imbalance
- spread
- microprice
- liquidity shocks
- trade aggressor imbalance

### Activity

- volume shocks
- trade intensity
- quote-update intensity

### Volatility

- short-horizon realized volatility
- volatility regime
- volatility shocks

### Cross-asset information

- Treasury futures
- USD futures or another liquid dollar proxy
- other equity-index futures

A more general model may eventually estimate an expected gold return from contemporaneous cross-asset movements:

\[
\widehat r_{GC,t}
=
\beta_1r_{YM,t}
+
\beta_2r_{Rates,t}
+
\beta_3r_{USD,t}
\]

and define the trading anomaly as the residual:

\[
\epsilon_{GC,t}
=
r_{GC,t}-\widehat r_{GC,t}.
\]

This may prove more robust than a simple GC/YM divergence.

---

## 1.3 Tertiary goal

If predictive information exists, determine whether it survives:

- bid/ask spreads
- commissions and exchange fees
- realistic execution latency
- slippage
- adverse selection
- contract rolls
- changing volatility regimes
- different times of day
- major economic announcements
- out-of-sample testing

Only after these tests should leverage, prop-firm rules, account size, or position sizing become central research questions.

---

# 2. Design Principles

## 2.1 Falsification before optimization

The system should first attempt to answer:

> Does the claimed effect exist?

before asking:

> How can we maximize returns from it?

Prefer:

1. event studies
2. conditional return analysis
3. controls and falsification tests
4. simple statistical models
5. realistic execution simulation
6. strategy optimization

in approximately that order.

Do not begin with a parameter search over entries, exits, stops, thresholds, and indicators.

---

## 2.2 Separate prediction from trading

A signal can predict price direction without producing a profitable strategy.

Always distinguish:

\[
E[R\mid Signal]
\]

from:

\[
E[P\&L\mid Signal, Execution].
\]

Research outputs should clearly separate:

- theoretical mid-price return
- executable bid/ask return
- net return after costs

---

## 2.3 Prefer orthogonal information

Do not accumulate numerous transformations of the same price series merely because they have different technical-analysis names.

RSI, MACD, stochastic oscillators, moving averages, Bollinger Bands, and similar indicators may be highly correlated.

Prefer additional signals that represent different mechanisms:

- relative displacement
- momentum
- order flow
- liquidity
- volatility regime
- cross-market information
- event context

The goal is incremental information, not indicator count.

---

## 2.4 Raw data is immutable

Downloaded market data is canonical source material.

Never modify raw data in place.

Use a conceptual hierarchy such as:

```text
raw
  ↓
curated
  ↓
features
  ↓
events
  ↓
experiments
```

Any derived dataset should be reproducible from upstream inputs and committed code/configuration.

---

## 2.5 Data does not belong in Git

Market data, large generated artifacts, DuckDB databases, caches, and credentials must live outside the repository or be gitignored.

Git contains:

- source code
- configuration
- documentation
- experiment metadata
- small fixtures
- reproducibility information

It should not contain downloaded historical market datasets.

---

## 2.6 Notebooks are consumers, not libraries

Notebooks are for:

- exploration
- visualization
- experimentation
- interpretation
- communicating results

Reusable calculations belong under `src/`.

Avoid implementing the canonical version of RSI, divergence, event detection, execution simulation, or statistical metrics inside notebook cells.

Prefer:

```python
from trading_research.features.divergence import calculate_divergence
```

over copying implementations between notebooks.

---

## 2.7 Explicit hypotheses before results

Whenever practical, document a hypothesis before inspecting the result.

For example:

```text
H001

GC that diverges negatively from YM while GC RSI(14) is below
50 will have a higher mean 120-second forward return than GC
at unconditional timestamps.
```

The project should preserve rejected hypotheses as well as successful ones.

A failed hypothesis is a research result, not a file to delete.

---

## 2.8 Guard aggressively against leakage

At minimum, research code must consider:

- lookahead bias
- future-derived contract selection
- overlapping event inflation
- survivorship bias where applicable
- data snooping
- parameter overfitting
- accidental train/test contamination
- timestamp misalignment
- asynchronous market observations

Random train/test splits are generally inappropriate for this type of time-series research.

Prefer chronological or walk-forward evaluation.

---

## 2.9 Optimize for reproducibility, not infrastructure sophistication

Do not introduce enterprise infrastructure merely because it is familiar.

Initially avoid unnecessary use of:

- Snowflake
- Databricks
- MLflow
- Airflow
- dbt
- Kafka
- Spark
- vector databases
- Delta Lake
- Iceberg
- Kubernetes

The initial system should be understandable and reproducible on a single MacBook Pro.

Introduce infrastructure only when an observed limitation requires it.

---

# 3. Technology Architecture

## 3.1 Python environment

Use `uv` for:

- Python version management
- dependency management
- virtual environment management
- lockfile generation

Canonical environment files:

```text
pyproject.toml
uv.lock
.python-version
```

Commit all three.

Ignore:

```text
.venv/
```

A fresh checkout should be recoverable with approximately:

```bash
uv sync
```

---

## 3.2 Initial Python stack

Expected core libraries include:

```text
databento
duckdb
polars
pyarrow
numpy
pandas
scipy
statsmodels
matplotlib
jupyterlab
ipykernel
pytest
ruff
```

Prefer Polars/DuckDB for large columnar operations.

Pandas remains acceptable where convenient, but avoid treating very large Pandas DataFrames as the canonical processing architecture.

---

# 4. Data Architecture

## 4.1 Primary vendor

Initial historical market data will come from **Databento**.

The account currently has:

```text
Historical-data credit: $125
Expiration: February 2027
```

Do not purchase large datasets until estimated costs have been reviewed.

Use Databento's historical cost-estimation capabilities before downloading data.

---

## 4.2 Initial research period

Initial historical coverage:

```text
Start: 2023-01-01
End: most recent appropriate complete period
```

Do not automatically use the newest observations as development data.

Reserve later periods for true out-of-sample evaluation whenever feasible.

---

## 4.3 Initial instruments

Primary:

```text
GC
YM
```

Conceptually:

- `GC`: COMEX Gold futures
- `YM`: E-mini Dow futures

Prefer futures-to-futures comparisons over GC versus the published cash DJI because futures:

- are directly tradable
- trade on comparable infrastructure
- have high-frequency timestamps
- avoid some asynchronous index-publication issues

The cash DJI may still be tested later as a falsification or replication case.

---

## 4.4 Continuous contracts

For initial exploratory research, use Databento's volume-based continuous contracts where appropriate.

Likely examples:

```text
GC.v.0
YM.v.0
```

This avoids premature implementation of manual futures-roll logic.

However:

- record the underlying contract mapping
- inspect roll periods
- do not assume continuous-series transitions are economically irrelevant
- revisit explicit contract handling before production-grade execution simulation

Any material change to this policy should be captured in an ADR.

---

## 4.5 Acquisition order

Spend data budget according to marginal information value.

### Phase A

Acquire inexpensive 1-second bar data sufficient to test:

```text
GC/YM divergence
+
GC RSI
→ future GC return
```

Likely schema:

```text
ohlcv-1s
```

### Phase B

If Phase A shows meaningful predictive effects, acquire GC top-of-book data sufficient to study:

- bid/ask spread
- depth
- book imbalance
- microprice
- crude order-flow imbalance
- executable entry/exit prices

Likely schema:

```text
mbp-1
```

### Phase C

Acquire comparable YM microstructure data if incremental research value justifies the cost.

### Phase D

Acquire richer MBO/order-level data only if simpler data demonstrates that the underlying phenomenon merits deeper investigation.

---

# 5. Storage Architecture

Use object storage as the durable canonical location for market datasets.

Preferred architecture:

```text
Databento
    ↓
ingestion
    ↓
Parquet
    ├── cloud object storage
    └── local SSD cache
             ↓
       DuckDB / Polars
             ↓
          notebooks
```

Cloudflare R2 or AWS S3 are acceptable object stores.

The exact provider should be isolated behind configuration rather than embedded throughout research code.

Example environment variables:

```text
TRADING_DATA_URI=s3://...
TRADING_CACHE_DIR=/Users/<user>/data/trading-research
```

Never commit credentials.

---

## 5.1 Storage format

Prefer:

```text
Parquet
```

for analytical market datasets.

Benefits include:

- compression
- column pruning
- predicate pushdown
- direct DuckDB access
- native Polars support
- portable storage
- cloud-object-store compatibility

---

## 5.2 Suggested object layout

Conceptually:

```text
market-data/
├── raw/
│   └── databento/
│       ├── schema=ohlcv-1s/
│       │   ├── symbol=GC.v.0/
│       │   │   ├── year=2023/
│       │   │   ├── year=2024/
│       │   │   └── ...
│       │   └── symbol=YM.v.0/
│       │
│       └── schema=mbp-1/
│
├── curated/
│   ├── bars_1s/
│   ├── features/
│   ├── signals/
│   └── events/
│
└── reference/
    ├── contracts/
    └── economic_calendar/
```

Do not overengineer partitioning before observing actual access patterns.

---

# 6. Repository Structure

Initial preferred layout:

```text
.
├── CLAUDE.md
├── AGENTS.md
├── README.md
├── pyproject.toml
├── uv.lock
├── .python-version
├── .gitignore
├── .env.example
│
├── notebooks/
│   ├── 00_databento_cost_estimates.ipynb
│   ├── 01_data_exploration.ipynb
│   ├── 02_gc_ym_divergence.ipynb
│   ├── 03_rsi_event_study.ipynb
│   └── 04_execution_costs.ipynb
│
├── docs/
│   ├── hypotheses.md
│   ├── methodology.md
│   ├── experiments.md
│   ├── data.md
│   └── adr/
│       ├── README.md
│       └── ...
│
├── memory/
│   ├── semantic/
│   └── episodic/
│
├── skills/
│
├── configs/
│   ├── data.yaml
│   └── experiments/
│
├── src/
│   └── trading_research/
│       ├── __init__.py
│       ├── data/
│       ├── features/
│       ├── signals/
│       ├── backtest/
│       └── validation/
│
├── tests/
│
├── artifacts/
│   └── .gitkeep
│
└── .agent/
    └── working/
```

---

# 7. Source-Code Responsibilities

## `src/trading_research/data/`

Responsible for:

- Databento API interaction
- cost estimates
- downloading data
- local/cloud storage abstraction
- contract metadata
- timestamp normalization
- continuous-contract resolution
- schemas

Likely modules:

```text
databento.py
storage.py
contracts.py
schemas.py
```

---

## `src/trading_research/features/`

Pure or mostly pure feature calculations.

Examples:

```text
divergence.py
momentum.py
order_flow.py
liquidity.py
volatility.py
cross_asset.py
```

Feature code should calculate information, not make trade decisions.

For example:

```text
features/divergence.py
```

calculates \(D_t\).

It should not decide:

```text
D_t < -2 → BUY
```

---

## `src/trading_research/signals/`

Combines features into candidate events or trade signals.

Example:

```text
gc_mean_reversion.py
```

may eventually combine:

```text
divergence
RSI
order flow
liquidity
volatility regime
```

into a candidate trade event.

---

## `src/trading_research/backtest/`

Responsible for:

- event detection
- signal cooldown/deduplication
- forward returns
- MFE
- MAE
- entry/exit simulation
- transaction costs
- P&L
- performance metrics

Possible modules:

```text
events.py
execution.py
metrics.py
```

---

## `src/trading_research/validation/`

Responsible for statistical and experimental validation.

Possible modules:

```text
bootstrap.py
walk_forward.py
controls.py
```

Prefer resampling whole trading days rather than treating correlated signals as IID observations.

---

# 8. Experiment Architecture

An experiment should be approximately reproducible from:

\[
\boxed{
Git\ commit
+
configuration
+
dataset/version
}
\]

Avoid hiding experiment parameters in notebook cells.

Use configuration files such as:

```yaml
experiment_id: gc_ym_rsi_v001

sample:
  start: "2023-01-01"
  end: "2024-12-31"

universe:
  target: GC.v.0
  reference:
    - YM.v.0

features:
  divergence:
    lookback_seconds: 30
    threshold_sigma: 2.0

  rsi:
    period: 14
    threshold: 50

event:
  cooldown_seconds: 300

outcomes:
  horizons_seconds:
    - 10
    - 30
    - 60
    - 120
    - 180
    - 300
```

---

# 9. Initial Statistical Method

Do not start with a complex trading simulator.

Start with an **event study**.

When a qualifying event occurs at time \(t\), calculate forward GC return for multiple horizons.

For each horizon report:

- number of independent events
- mean return
- median return
- win probability
- standard deviation
- confidence interval
- maximum favorable excursion
- maximum adverse excursion
- relevant return quantiles

Compare:

```text
all timestamps
RSI only
divergence only
divergence + RSI
random-time controls
```

Prevent a 30-second persistent condition from being counted as 30 independent signals.

Use threshold crossings and/or an explicit cooldown.

---

# 10. Initial Incremental-Prediction Framework

Once event-study infrastructure works, estimate whether additional signals improve prediction conditional on the baseline.

A useful initial target is:

\[
Y_t =
1\{
R_{GC,t+h}
>
TransactionCosts
\}.
\]

Start with simple, interpretable models such as logistic regression.

For example:

```text
M0 = divergence + RSI

M1 = M0 + order-flow imbalance

M2 = M1 + liquidity

M3 = M2 + volatility regime

M4 = M3 + rates + USD

M5 = M4 + time/event context
```

Evaluate incremental information using:

- out-of-sample log loss
- Brier score
- calibration
- likelihood improvement
- coefficient stability
- economic expected value

A higher classification accuracy alone is not sufficient evidence of a useful trading signal.

---

# 11. Falsification Tests

Actively attempt to disprove promising effects.

At minimum consider:

### Random-time control

Sample timestamps matching the signal's time-of-day distribution.

### RSI-only control

Determine whether divergence contributes beyond RSI.

### Divergence-only control

Determine whether RSI adds information.

### YM versus DJI

Determine whether apparent divergence depends on characteristics of the published cash index.

### Time-of-day

Determine whether results are concentrated in particular market sessions.

### News/event windows

Separate major scheduled macroeconomic releases from ordinary trading periods.

### Signal permutation

Shuffle signal timestamps or labels where statistically appropriate.

### Regime tests

Compare:

- high versus low volatility
- high versus low liquidity
- high versus low volume

### Out-of-sample replication

A result discovered in development data must survive untouched chronological data before being treated as credible.

---

# 12. Agentic Memory Architecture

Use filesystem-first agent memory.

Do not introduce a vector database initially.

Memory types have different authority and write thresholds.

---

## 12.1 Working memory

Purpose:

> What is the agent doing right now?

Location:

```text
.agent/working/
```

Examples:

- active task
- scratch calculations
- current plan
- open questions
- temporary pointers

This directory is ephemeral and gitignored.

Deleting it must not destroy project knowledge.

---

## 12.2 Episodic memory

Purpose:

> What did we try, and what happened?

Location:

```text
memory/episodic/
```

Store compact summaries of meaningful research/development episodes.

Prefer references to canonical experiment records instead of duplicating large results.

Example:

```yaml
id: EXP-017
task: Test GC/YM divergence with RSI
outcome:
  win_rate: 0.534
lesson:
  RSI added little incremental value
artifact:
  docs/experiments.md#EXP-017
```

---

## 12.3 Semantic memory

Purpose:

> What does the project currently believe to be true?

Location:

```text
memory/semantic/
```

Potential files:

```text
project.md
data-sources.md
market-conventions.md
glossary.md
```

Semantic memory must distinguish:

- verified facts
- working assumptions
- preliminary empirical findings

Do not promote a single experimental observation into a general fact.

Include provenance where appropriate.

---

## 12.4 Procedural memory

Purpose:

> How should recurring work be performed?

Location:

```text
skills/
```

Example skills:

```text
skills/
├── acquire-databento-data/
│   └── SKILL.md
├── run-event-study/
│   └── SKILL.md
└── validate-backtest/
    └── SKILL.md
```

Do not modify a canonical skill merely because one experiment happened to work.

Procedural changes should reflect repeatable and generalizable improvements.

---

# 13. ADR Governance

Use Architectural Decision Records for significant deliberate decisions.

Location:

```text
docs/adr/
```

Examples:

```text
0001-use-parquet-for-analytical-storage.md
0002-use-object-storage-for-market-data.md
0003-use-volume-continuous-contracts-in-v1.md
0004-run-event-studies-before-strategy-optimization.md
```

An ADR should include:

```text
Title
Status
Context
Decision
Alternatives considered
Consequences
Revisit conditions
References
```

ADRs are append-only historical records.

If an accepted decision changes:

1. create a new ADR;
2. identify the prior ADR as superseded;
3. preserve the original reasoning.

Do not silently rewrite architectural history.

---

# 14. Authority Hierarchy

When project information conflicts, use approximately:

```text
executable code/configuration
        ↓
accepted ADRs
        ↓
approved procedural skills
        ↓
semantic memory
        ↓
episodic memory
        ↓
working memory
```

Code describes what the system actually does.

ADRs describe what it is intentionally designed to do.

A conflict between implementation and an accepted ADR should be treated as either:

- a bug
- architectural drift
- or evidence that a new ADR is required

rather than silently choosing whichever source was read most recently.

---

# 15. Initial ADR Candidates

Create ADRs only for decisions judged sufficiently important to constrain future work.

Good initial candidates include:

### ADR-0001: Use Parquet as the primary analytical storage format

Rationale:

- columnar
- compressed
- portable
- queryable directly by DuckDB and Polars

### ADR-0002: Keep canonical market data outside Git in object storage

Rationale:

- data volume
- durability
- cloud backup
- separation of source and data

### ADR-0003: Use volume-based continuous futures for V1 exploratory analysis

Rationale:

- reduce premature roll-management complexity
- preserve ability to revisit explicit contract handling later

### ADR-0004: Separate features from trading signals

Rationale:

- permits incremental-information testing
- prevents feature definitions from embedding trading logic

### ADR-0005: Require event-study evidence before strategy optimization

Rationale:

- reduce overfitting
- distinguish predictive effects from trading-rule optimization

Do not create ADRs for trivial implementation details.

---

# 16. Initial Work Plan

## Step 1: Repository initialization

Initialize and sync the Python project:

```bash
uv init
uv sync
```

Add required dependencies.

Create:

```text
notebooks/
docs/
docs/adr/
memory/semantic/
memory/episodic/
skills/
configs/experiments/
tests/
artifacts/
.agent/working/
```

---

## Step 2: Git hygiene

Ensure `.gitignore` excludes at least:

```text
.venv/
.env
data/
.agent/working/
.ipynb_checkpoints/
__pycache__/
*.py[cod]
*.duckdb
*.db
.pytest_cache/
.ruff_cache/

artifacts/*
!artifacts/.gitkeep
```

Commit:

```text
pyproject.toml
uv.lock
.python-version
```

---

## Step 3: Establish project governance

Create:

```text
AGENTS.md
docs/hypotheses.md
docs/methodology.md
docs/experiments.md
docs/adr/README.md
```

Create initial ADRs for decisions that are sufficiently settled.

---

## Step 4: Configure storage

Choose initial cloud object storage.

Likely options:

```text
Cloudflare R2
AWS S3
```

Create local cache outside the repository.

Define configuration through environment variables or `configs/data.yaml`.

Do not hard-code credentials or user-specific paths.

---

## Step 5: Build Databento cost estimator

The first notebook should be:

```text
notebooks/00_databento_cost_estimates.ipynb
```

Its purpose is to determine the highest-information allocation of the available $125 historical-data credit.

Estimate costs for combinations such as:

```text
GC.v.0 + YM.v.0
ohlcv-1s
2023-01-01 onward

GC.v.0
mbp-1
2023-01-01 onward

GC.v.0 + YM.v.0
mbp-1
2023-01-01 onward

GC.v.0
mbo
selected periods
```

Do not download expensive data merely to discover its price.

---

## Step 6: Download minimum viable dataset

Acquire enough 1-second GC/YM history to test the primary hypothesis.

Store:

1. untouched raw download
2. normalized/curated Parquet
3. metadata sufficient to reproduce the request

Record:

- Databento dataset
- schema
- symbols
- symbology type
- date range
- acquisition date
- cost
- relevant contract mappings

---

## Step 7: Validate data before research

Before constructing signals:

- inspect gaps
- confirm timestamp conventions
- inspect contract transitions
- compare GC and YM trading sessions
- identify missing intervals
- verify continuous-contract behavior
- characterize basic volume/liquidity patterns

Do not interpret strategy results before establishing data quality.

---

## Step 8: Implement baseline features

Implement reusable source functions for:

```text
returns
RSI
rolling volatility
standardized returns
GC/YM divergence
```

Add unit tests for calculations whose correctness can be independently verified.

---

## Step 9: Run first event study

Test:

```text
divergence only
RSI only
divergence + RSI
```

Measure forward returns at predetermined horizons.

Apply event deduplication/cooldown.

Do not optimize thresholds extensively.

---

## Step 10: Decide whether richer data is justified

Only purchase richer market-microstructure data if the baseline effect is sufficiently interesting.

A weak signal such as:

```text
P(win) ≈ 50%
near-zero expected forward return
```

does not justify expensive order-book research.

A persistent out-of-sample effect with economically meaningful gross returns may justify:

```text
GC mbp-1
YM mbp-1
possibly MBO
```

---

# 17. Research Standard

The desired outcome is not a beautiful backtest.

The desired outcome is **a result that remains credible after attempting to destroy it**.

A potentially interesting signal should survive questions such as:

- Does it work on unseen periods?
- Does it work after realistic execution?
- Is it driven by three unusual days?
- Is it merely an RSI effect?
- Is it merely an equity-market effect?
- Does it disappear around contract rolls?
- Does it disappear when DJI is replaced with YM?
- Does it depend on hindsight-selected parameters?
- Does it survive a pessimistic slippage assumption?
- Does another data vendor reproduce it?
- Can the rule be specified precisely enough that two independent implementations produce substantially the same trades?

Treat negative findings as useful results.

The project succeeds if it determines that an attractive-looking trading idea does **not** survive rigorous testing just as surely as it succeeds if it discovers a durable edge.

---

# 18. Current Working Hypothesis

The initial economic story worth testing is:

> Gold occasionally becomes temporarily displaced relative to related markets. A sufficiently unusual displacement may mean-revert over tens to hundreds of seconds, particularly when immediate selling pressure is exhausting and market liquidity remains normal.

A more sophisticated eventual formulation may therefore resemble:

```text
large unexplained GC displacement
+
short-term momentum condition
+
reversing order flow
+
normal liquidity
+
non-extreme volatility
+
no major information event
→
elevated probability of short-horizon mean reversion
```

This is a hypothesis, not an accepted fact.

Every component must earn its place through incremental out-of-sample information and economic value.

---

# 19. Non-Goals for V1

Do not initially optimize for:

- automated live trading
- broker integration
- prop-firm evaluation rules
- portfolio optimization
- multi-strategy orchestration
- reinforcement learning
- neural-network prediction
- low-latency execution
- colocated infrastructure
- millisecond-level production trading
- sophisticated distributed compute

The initial objective is much narrower:

\[
\boxed{\text{Determine whether a real, reproducible short-horizon signal exists.}}
\]

Everything else follows from that result.

`docs/trading-strategy.md` documents commercial/prop-firm context (funded-account mechanics, firm comparisons, forward-looking success criteria) for future versions. These remain non-goals for V1 — the document exists to inform research-question priority and later simulation constructs, not to pull prop-firm rules or account mechanics into V1 scope.