# Richer Than Marc

[Marc Rich](https://en.wikipedia.org/wiki/Marc_Rich) is perhaps the most famous commodity trader of all time. Freakonomics Radio did a nice [episode](https://freakonomics.com/podcast/the-most-powerful-people-youve-never-heard-of/) about him and the birth of the modern commodity trader.

This repository is a research environment for testing short-horizon futures trading hypotheses with reproducible, statistically defensible methods. It is a falsification exercise, not a trading system.

## The question

Do short-horizon divergences between COMEX gold futures (`GC`) and E-mini Dow futures (`YM`), measured on 1-second bars and optionally combined with RSI, volatility, activity, and cross-asset (rates/USD) information, predict subsequent gold returns? And if so, does the effect survive realistic transaction costs?

The hypothesis came from a retail trading-education webinar. The project was set up to test that claim, not assume it (see [`docs/trading-strategy.md`](docs/trading-strategy.md)).

## Findings so far

**No durable, cost-clearing edge has been found.** Across 16 pre-registered hypotheses and 25 logged experiments, a small GC/YM divergence effect is statistically real. It survives time-of-day, volatility-regime, and permutation-null falsification tests. However, it peaks at roughly +0.22 bps, well under a single round-trip transaction cost. Every candidate that looked economically interesting on one chronological split failed on a second, independent fold.

The full write-up is in [`docs/20260823_detailed_findings.md`](docs/20260823_detailed_findings.md). The out-of-sample holdout (2025-09-01 onward) has deliberately not been opened.

## How the research is organized

| Path | Contents |
|---|---|
| [`docs/hypotheses.md`](docs/hypotheses.md) | Every hypothesis, stated with its test plan and support criteria before results were inspected. Rejected ones are kept. |
| [`docs/experiments.md`](docs/experiments.md) | Experiment log (EXP-001 onward) with results and interpretation |
| [`docs/methodology.md`](docs/methodology.md) | Event-study protocol, controls, and the incremental-model (M0–M5) framework |
| [`docs/adr/`](docs/adr/) | Architectural decision records (storage, continuous contracts, holdout split, session-scoped returns, ...) |
| [`docs/data.md`](docs/data.md) | Data acquisition records and cost estimates |
| [`configs/experiments/`](configs/experiments/) | A-priori parameters for each experiment |
| [`src/trading_research/`](src/trading_research/) | Reusable library code: `data`, `features`, `signals`, `backtest`, `validation` |
| [`notebooks/`](notebooks/) | Analysis notebooks; they consume `src/`, they do not define canonical calculations |
| [`memory/`](memory/), [`CLAUDE.md`](CLAUDE.md), [`AGENTS.md`](AGENTS.md) | Filesystem-based memory and instructions for the AI coding agents used in this project |

Design principles: falsification before optimization, chronological (never random) train/test splits, immutable raw data, and documented hypotheses before results.

## Setup

Requires [uv](https://docs.astral.sh/uv/).

```bash
uv sync
uv run pytest
```

Market data is **not** included. It was purchased from [Databento](https://databento.com/) (`GLBX.MDP3`, `ohlcv-1s`, volume-based continuous contracts) and is stored outside the repository. To reproduce the analysis, you need your own Databento account. Copy `.env.example` to `.env`, fill in your own credentials and storage location, and then see `notebooks/00_databento_cost_estimates.ipynb` and `notebooks/00c_databento_download.ipynb`. Estimate costs before you download anything.

## Disclaimer

This is personal research, published for educational purposes. It is not investment advice, and nothing here is a recommendation to trade any instrument. Futures trading carries substantial risk of loss. The findings above are mostly negative.

## License

[MIT](LICENSE)
