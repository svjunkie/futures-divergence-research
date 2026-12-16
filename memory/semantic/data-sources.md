# Data sources

What the project currently believes/has decided about its data acquisitions.
Full detail and provenance lives in `docs/data.md`; this file is the durable
summary. See CLAUDE.md Section 12.3.

## Verified facts (decisions made, not experimental findings)

* **DataBento is the primary historical market-data vendor** for GC (COMEX
  gold futures) and YM (E-mini Dow futures), via dataset `GLBX.MDP3`, using
  volume-based continuous contracts (`GC.v.0`, `YM.v.0`) per
  [ADR-0003](../../docs/adr/0003-volume-continuous-contracts-v1.md).
* **Acquired (2026-08-21):** GC + YM `ohlcv-1s` bars for 2024-06-01 through
  2026-02-01 — decided, downloaded, normalized to curated Parquet, and
  uploaded to R2. Actual cost $86.40 (~69% of the $125 historical-data
  credit), job `GLBX-20260821-SJMD6WHSAP`. Continuous-contract roll mapping
  resolved and recorded. Full detail in `docs/data.md` Acquisition 001.
* The 2024-06-01–2026-02-01 window was chosen for its mix of VIX volatility
  regimes (calm/elevated/stressed) and multiple GC high-realized-vol events,
  based on a regime scan (`notebooks/00b_volatility_regime_scan.ipynb`), not
  arbitrarily or because it's the most recent window available.
* **Acquired (2026-08-22):** ZN.v.0 (10-Year T-Note futures, rates proxy)
  + 6E.v.0 (Euro FX futures, inverse USD proxy) `ohlcv-1s` bars for
  2024-06-01 through 2025-08-31 (development period only, ADR-0006 — the
  holdout was deliberately not purchased) — for [[H011]]'s cross-asset
  residual model. Actual cost $35.85, matching EXP-018's estimate exactly,
  job `GLBX-20260822-MLKRHNRXN3`. Downloaded, normalized, uploaded to R2.
  Full detail in `docs/data.md` Acquisition 002. **Validated
  (2026-08-22)** — same gap/timestamp/session-overlap checks Acquisition
  001 got, no data-quality blocker. Two real differences from GC/YM to
  carry into [[H011]]'s feature construction: ZN and 6E are markedly
  sparser than GC/YM at the 1-second level (`pct_1s` ~35% vs. ~54–55%),
  and ZN is the thinnest-trading of the four symbols, driving most of a
  four-way GC/YM/ZN/6E session-overlap shortfall (ZN-involving pairs at
  91.8–92.4% Jaccard overlap vs. 95.9–96.8% for GC/YM/6E pairs — larger
  than GC/YM's own ~1–3% overnight asymmetry, not the same order of
  magnitude). The ADR-0007 session-boundary threshold
  (`min_gap_seconds = 900`, originally calibrated on GC/YM alone) was
  independently re-checked against ZN/6E's own gap distribution and
  confirmed to still hold — not just assumed to transfer. See
  `docs/data.md` Acquisition 002 (Validation) and
  `notebooks/22_cross_asset_data_exploration.ipynb` (EXP-020).
* Remaining budget after both acquisitions: **$2.76** of the original
  $125 credit (97.8% spent) — effectively none left for a future `mbp-1`
  purchase (Phase B, CLAUDE.md Section 4.5) or for backfilling ZN/6E's
  2025-09-01 onward holdout without a fresh credit allocation.

* **The curated `ohlcv-1s` data is a sparse, trade-driven event series, not
  a fixed 1-second grid.** A bar exists only when a trade prints; quiet
  seconds are simply absent (no zero-volume placeholder rows). Any
  lookback/lookahead feature computation (RSI, trailing/forward return,
  divergence, event windows) must use timestamp-based/asof lookups, never
  row-offset (`shift(n)`) arithmetic — already the pattern in
  `features/returns.py` and `features/divergence.py`. Verified in
  `notebooks/01_data_exploration.ipynb` Section 1.
* **`ts_event` is instant-correct, stored as `timestamp[ns, tz=UTC]`** in
  the curated Parquet (confirmed via PyArrow schema + a spot check against
  the CME Globex Sunday 6pm ET open). The `America/Los_Angeles` label
  sometimes seen via `duckdb.read_parquet(...).df()` is a DuckDB
  session-display artifact (DuckDB defaults its `TimeZone` setting to the
  host machine's local zone) — not a stored property, and not a
  reproducibility risk for the data itself. Pin `TimeZone` explicitly (or
  convert immediately after reading) in any new DuckDB session rather than
  relying on the ambient default, since code that implicitly depends on
  display timezone (e.g. `.dt.hour` without pinning a zone) would behave
  differently on a different machine. Verified in
  `notebooks/01_data_exploration.ipynb` Section 2.
* **GC and YM share the same session skeleton** (daily ~5-6pm ET
  maintenance halt, Friday-to-Sunday weekly close) but have a modest
  (~1-3%), overnight-concentrated liquidity asymmetry — GC trades more
  continuously than YM during Asian-session hours. Cross-instrument
  features must asof-join (as `features/divergence.py` already does), not
  assume shared timestamps. Verified in
  `notebooks/01_data_exploration.ipynb` Section 3.
* **The `instrument_id` jump noted in `docs/data.md` Acquisition 001 is
  resolved and is not a data-quality issue.** It's CME's 2023 Globex
  `SecurityID`-range expansion (effective 2023-05-15, per CME Globex
  Notice) surfacing in this sample only when each product's
  volume-leading continuous contract first rotates onto a
  post-expansion-listed contract — at a different calendar date per
  product (YM: 2024-06-19, GC: 2025-05-30) depending on each one's own
  listing/roll cadence. See `docs/data.md` Acquisition 001 and
  `notebooks/01_data_exploration.ipynb` Section 5 for the full resolution
  and verification against raw `.dbn.zst` metadata.

## Working assumptions

* Full-history `mbp-1` for both GC and YM together ($217.32, priced but not
  purchased) is out of reach of the current credit; if microstructure data is
  pursued later it will need to be GC-only and/or a narrower date window.
* Gap fragmentation (more short/medium within-session quiet periods) is
  mildly elevated around *every* volume-based continuous-contract roll
  boundary, for both symbols — not specific to the `instrument_id`
  numbering-scheme jump. Plausibly a brief liquidity-handoff effect right
  after a volume-based roll. Worth accounting for in roll-aware feature or
  event-study design later (e.g. treating dates within a few days of a
  roll as a distinct liquidity regime). Preliminary empirical observation
  from `notebooks/01_data_exploration.ipynb` Section 5, not yet
  independently re-verified.

## Provenance

`docs/data.md` (Acquisitions 001, 002), `docs/experiments.md` EXP-000,
EXP-018, EXP-019, EXP-020, `notebooks/00_databento_cost_estimates.ipynb`,
`notebooks/00b_volatility_regime_scan.ipynb`,
`notebooks/00c_databento_download.ipynb`,
`notebooks/01_data_exploration.ipynb`,
`notebooks/20_cross_asset_cost_estimates.ipynb`,
`notebooks/21_cross_asset_download.ipynb`,
`notebooks/22_cross_asset_data_exploration.ipynb`, commits `3952c9d`,
`e4b0434`.
