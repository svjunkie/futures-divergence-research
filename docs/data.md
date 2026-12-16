# Data

Canonical record of market-data acquisitions: what was requested, why, at
what cost, and (once downloaded) where it lives. See CLAUDE.md Section 16
Step 6 for the required fields, and Section 4/5 for the storage architecture
this feeds.

Raw data itself is never committed to Git (Section 2.5) — this file records
metadata about acquisitions, not the data.

---

## DataBento acquisitions

### Acquisition 001: GC + YM `ohlcv-1s`, 2024-06-01 – 2026-02-01

* **Status:** Acquired 2026-08-21.
* **Vendor:** DataBento
* **Dataset:** `GLBX.MDP3` (CME Globex — covers both GC and YM)
* **Schema:** `ohlcv-1s`
* **Symbols:** `GC.v.0`, `YM.v.0`
* **Symbology type (`stype_in`):** `continuous` (volume-based continuous
  contracts, per [ADR-0003](adr/0003-volume-continuous-contracts-v1.md))
* **Date range:** 2024-06-01 through 2026-02-01 (610 calendar days)
* **Actual cost:** $86.40 (69.1% of the $125 credit)
  * `job['id']: 'GLBX-20260821-SJMD6WHSAP'`
  * `job['cost_usd']: 86.39543168246746`
* **Acquisition date:** 2026-08-21 (job `GLBX-20260821-SJMD6WHSAP` submitted
  and completed same day)
* **Contract mappings:** resolved via `client.symbology.resolve()`
  (`stype_in=continuous`, `stype_out=instrument_id`) over 2024-06-01 –
  2026-02-01, from `notebooks/00c_databento_download.ipynb` step 6. Values
  are DataBento's assigned `instrument_id`s (matching the `instrument_id`
  field in the downloaded records), not human-readable contract codes
  (e.g. `GCZ4`) — a further symbology/definitions lookup would be needed to
  translate these if that's ever wanted.

  **GC.v.0**

  | Start | End | Instrument ID |
  |-------|-----|---------------|
  | 2024-05-31 | 2024-07-31 | 2017 |
  | 2024-07-31 | 2024-11-29 | 393 |
  | 2024-11-29 | 2025-01-31 | 1551 |
  | 2025-01-31 | 2025-03-30 | 19604 |
  | 2025-03-30 | 2025-05-30 | 287 |
  | 2025-05-30 | 2025-07-31 | 42008094 |
  | 2025-07-31 | 2025-11-27 | 39231 |
  | 2025-11-27 | 2026-01-30 | 42001025 |
  | 2026-01-30 | 2026-02-01 | 42000890 |

  **YM.v.0**

  | Start | End | Instrument ID |
  |-------|-----|---------------|
  | 2024-05-31 | 2024-06-19 | 80420 |
  | 2024-06-19 | 2024-09-18 | 42012334 |
  | 2024-09-18 | 2024-12-18 | 42006053 |
  | 2024-12-18 | 2025-03-19 | 42002868 |
  | 2025-03-19 | 2025-06-18 | 42003068 |
  | 2025-06-18 | 2025-09-17 | 42003287 |
  | 2025-09-17 | 2025-12-17 | 42004629 |
  | 2025-12-17 | 2026-02-01 | 42005850 |

  Note the id-magnitude jump partway through both series (small
  4-6 digit ids early on, 8-digit ids from mid-2025 onward). **Resolved**
  in `notebooks/01_data_exploration.ipynb` Section 5: CME Group expanded
  the Globex `SecurityID` field's usable range (previously ~1,000,000
  values) to its full 10-digit capacity, effective 2023-05-15 (CME Globex
  Notice, April 2023), to support listing more instruments. New instrument
  ids assigned after that date come from the newly opened range — the
  8-digit, `42xxxxxx`-prefixed ids seen here. Each specific contract month
  keeps the id it was assigned at listing time, and only the
  currently-front (volume-leading) contract feeds the `.v.0` continuous
  series, so the transition shows up at a different calendar date per
  product depending on each one's own listing/roll cadence (YM rotates
  onto a post-2023 id almost immediately in this sample, 2024-06-19; GC's
  front-month contract doesn't cross over until 2025-05-30). Verified
  against the raw `.dbn.zst` files' own embedded `DBNStore.mappings`
  (clean, non-overlapping id assignment at each roll boundary) and
  per-id row density (proportional to each id's active date span, no
  duplication or anomaly at the transition). **Not a data-quality issue**
  — safe to treat `instrument_id` as provenance metadata.

  Separately, gap fragmentation (more short/medium within-session quiet
  periods) is mildly elevated around *every* continuous-contract roll
  boundary for both symbols, not specifically the id-jump ones — a
  general volume-based-continuous-contract roll effect (ADR-0003), not
  related to the id-numbering scheme. See notebook Section 5 for detail.

**Rationale:** Phase A of the acquisition order (Section 4.5) — the minimum
viable dataset to test the primary GC/YM divergence + RSI hypothesis. Spends
~70% of the free historical-data credit, leaving ~$38.60 for a future,
narrower `mbp-1` purchase (Phase B) if Phase A shows a meaningful effect.
The 2024-06-01–2026-02-01 window was chosen (over other trailing windows) by
comparing VIX and GC realized-volatility regime coverage — it captures a mix
of calm/elevated/stressed VIX regimes and multiple GC high-volatility events
without materially exceeding the recent-window costs; see
`notebooks/00b_volatility_regime_scan.ipynb` for the regime scan and
`notebooks/00_databento_cost_estimates.ipynb` (cells 12–15) for the full
comparison and decision notes.

**Pricing context (same dataset/date range, priced for planning only — not purchased):**

| Phase | Scenario | Schema | Symbols | Est. cost | % of budget |
|-------|----------|--------|---------|-----------|--------------|
| A | GC + YM, full history | `ohlcv-1s` | GC.v.0, YM.v.0 | $86.40 | 69.1% |
| B | GC only, full history | `mbp-1` | GC.v.0 | $76.89 | 61.5% |
| B+C | GC + YM, full history | `mbp-1` | GC.v.0, YM.v.0 | $217.32 | 173.9% (exceeds budget) |
| D | GC only, one month (2026-01-01–2026-01-31) | `mbo` | GC.v.0 | $12.02 | 9.6% |

Phases B/C/D are not to be purchased unless Phase A shows a meaningful effect
(CLAUDE.md Section 16, Step 10). Full-history `mbp-1` for both symbols alone
exceeds the entire credit, confirming that microstructure data acquisition
must be scoped to GC-only and/or narrower windows if pursued later.

**Provenance:** `notebooks/00_databento_cost_estimates.ipynb` (cost query +
decision), `notebooks/00b_volatility_regime_scan.ipynb` (window selection),
`docs/experiments.md` EXP-000, commits `3952c9d`, `e4b0434`.

**Storage (once downloaded):** Raw Parquet under
`raw/databento/schema=ohlcv-1s/symbol=<GC.v.0|YM.v.0>/year=YYYY/` in
Cloudflare R2 per `configs/data.yaml` and
[ADR-0002](adr/0002-object-storage-outside-git.md); local cache under
`TRADING_CACHE_DIR`.

**Validation:** `notebooks/01_data_exploration.ipynb` (CLAUDE.md Section
16 Step 7) — gap characterization, timestamp-convention verification,
GC/YM session-overlap, baseline liquidity, and the `instrument_id`
investigation above. Nothing found blocks feature/event-study work; see
the notebook's summary for the full list of assumptions downstream code
should make.

---

## Pricing context: H011 cross-asset candidates (priced 2026-08-22, not purchased)

Priced ahead of any purchase (CLAUDE.md Section 16 Step 5), for
[[H011]]'s cross-asset residual model — `ZN.v.0` (10-Year T-Note futures,
rates proxy) and `6E.v.0` (Euro FX futures, an inverse USD proxy, chosen
over ICE's DX to stay on `GLBX.MDP3` and avoid a second dataset). Same
schema (`ohlcv-1s`), symbology (continuous, ADR-0003), and dataset as
Acquisition 001.

| Window | Symbols | Est. cost | % of remaining budget ($38.60) |
|--------|---------|-----------|--------------------------------|
| Full history (2024-06-01–2026-02-01) | ZN.v.0 | $20.79 | 53.9% |
| Full history (2024-06-01–2026-02-01) | 6E.v.0 | $25.11 | 65.1% |
| Full history (2024-06-01–2026-02-01) | ZN.v.0 + 6E.v.0 | $45.91 | 118.9% — **exceeds remaining budget** |
| Development period only (2024-06-01–2025-08-31, ADR-0006) | ZN.v.0 | $15.92 | 41.2% |
| Development period only (2024-06-01–2025-08-31, ADR-0006) | 6E.v.0 | $19.93 | 51.6% |
| Development period only (2024-06-01–2025-08-31, ADR-0006) | ZN.v.0 + 6E.v.0 | $35.85 | 92.9% — fits, $2.76 left over |

**Decision: acquired the development-period-only rescope** (2026-08-22,
user go-ahead following EXP-018's review) — see Acquisition 002 below.
See H011 (`docs/hypotheses.md`) for the hypothesis this data will test and
`notebooks/20_cross_asset_cost_estimates.ipynb` / EXP-018
(`docs/experiments.md`) for the full pricing detail.

---

### Acquisition 002: ZN + 6E `ohlcv-1s`, 2024-06-01 – 2025-08-31 (H011 cross-asset candidates)

* **Status:** Acquired 2026-08-22.
* **Vendor:** DataBento
* **Dataset:** `GLBX.MDP3` (CME Globex — covers both ZN and 6E)
* **Schema:** `ohlcv-1s`
* **Symbols:** `ZN.v.0` (10-Year T-Note futures, rates proxy), `6E.v.0`
  (Euro FX futures, inverse USD proxy)
* **Symbology type (`stype_in`):** `continuous` (volume-based continuous
  contracts, per [ADR-0003](adr/0003-volume-continuous-contracts-v1.md))
* **Date range:** 2024-06-01 through 2025-08-31 (development period only,
  ADR-0006 — deliberately narrower than Acquisition 001's window; the
  2025-09-01 onward holdout was not purchased, consistent with Section 4.2
  and every prior hypothesis's development/holdout separation)
* **Actual cost:** $35.85 — matched EXP-018's estimate exactly. Combined
  with Acquisition 001 ($86.40), $122.25 of the original $125 credit is
  now spent (97.8%), leaving $2.76.
  * `job['id']: 'GLBX-20260822-MLKRHNRXN3'`
  * `job['cost_usd']: 35.85`
* **Acquisition date:** 2026-08-22 (job `GLBX-20260822-MLKRHNRXN3`
  submitted and completed same day)
* **Contract mappings:** resolved via `client.symbology.resolve()`
  (`stype_in=continuous`, `stype_out=instrument_id`) over
  2024-06-01–2025-08-31, from `notebooks/21_cross_asset_download.ipynb`
  step 6.

  **ZN.v.0**

  | Start | End | Instrument ID |
  |-------|-----|---------------|
  | 2024-05-31 | 2024-08-30 | 42002321 |
  | 2024-08-30 | 2024-11-28 | 42000697 |
  | 2024-11-28 | 2025-02-28 | 42002219 |
  | 2025-02-28 | 2025-05-30 | 42004113 |
  | 2025-05-30 | 2025-08-29 | 42066706 |
  | 2025-08-29 | 2025-08-31 | 42002111 |

  **6E.v.0**

  | Start | End | Instrument ID |
  |-------|-----|---------------|
  | 2024-05-31 | 2024-06-17 | 131197 |
  | 2024-06-17 | 2024-09-16 | 201330 |
  | 2024-09-16 | 2024-12-16 | 147644 |
  | 2024-12-16 | 2025-03-17 | 42272 |
  | 2025-03-17 | 2025-06-16 | 12494 |
  | 2025-06-16 | 2025-08-31 | 3624 |

  Unlike GC/YM's `instrument_id` history (`docs/data.md` Acquisition 001),
  ZN's ids are all in the post-2023 8-digit `42xxxxxx`-prefixed range
  throughout this window (never crosses the id-expansion boundary within
  this shorter, more recent range), while 6E's ids stay in the older
  small-integer range throughout — each product's own roll/listing cadence
  relative to the 2023-05-15 id-expansion date, not a data-quality issue
  (same explanation as Acquisition 001's `instrument_id` note). Not yet
  independently re-verified against the raw `.dbn.zst` files'
  `DBNStore.mappings` the way Acquisition 001 was — should be done in
  `notebooks/01_data_exploration.ipynb`-style validation before this data
  is used in H011's feature construction (Test plan Step 3).

**Rationale:** H011's cross-asset residual model (`docs/hypotheses.md`)
needs a rates and a USD proxy alongside the existing GC/YM series. Priced
and decided in EXP-018 (`docs/experiments.md`): full-history ZN+6E
($45.91) exceeded the $38.60 remaining credit; this development-period-
only rescope ($35.85) fits, leaving $2.76 — effectively no further
acquisition budget remains without a fresh credit allocation.

**Provenance:** `notebooks/20_cross_asset_cost_estimates.ipynb` (cost
query), `notebooks/21_cross_asset_download.ipynb` (submission + download +
normalize + upload + contract-mapping resolution), `docs/experiments.md`
EXP-018.

**Storage (once downloaded):** Raw Parquet under
`raw/databento/schema=ohlcv-1s/symbol=<ZN.v.0|6E.v.0>/year=YYYY/` in
Cloudflare R2 per `configs/data.yaml` and
[ADR-0002](adr/0002-object-storage-outside-git.md); local cache under
`TRADING_CACHE_DIR`.

**Validation:** Complete (2026-08-22) —
`notebooks/22_cross_asset_data_exploration.ipynb`, EXP-020
(`docs/experiments.md`). Same gap/timestamp/session-overlap checks
Acquisition 001 got, plus a new four-way GC/YM/ZN/6E overlap check
specific to H011's joint regression. No data-quality blocker found
(sparse trade-driven event series confirmed, `ts_event` instant-correct,
raw `.dbn.zst` mappings independently confirm the contract-mapping table
above, roll-boundary gap fragmentation matches the ADR-0003 pattern
already found for GC/YM). Two findings differ materially from GC/YM and
must inform H011's feature construction rather than being assumed away:

- ZN and 6E are markedly sparser than GC/YM at the 1-second level
  (`pct_1s` ~35.0%/~35.7% vs. GC/YM's ~53.8%/~54.9%).
- ZN is the thinnest-trading of the four symbols at the minute level
  (411,910 active minutes over the shared window vs. 432k–438k for
  GC/YM/6E) and drives most of the four-way overlap shortfall: every
  ZN-involving pair sits at 91.8–92.4% Jaccard overlap vs. 95.9–96.8%
  for GC/YM/6E pairs — larger than GC/YM's own ~1–3% overnight
  asymmetry (`01_data_exploration.ipynb`), not the same order of
  magnitude. 89.0% of any-symbol-active minutes have bars in all four
  symbols simultaneously.

H011's asof/backward-join of YM, ZN, and 6E onto GC should sanity-check
the ZN leg's join distances specifically before trusting the resulting
features.

The notebook also independently re-checked the ADR-0007 session-boundary
threshold (`min_gap_seconds = 900`, 15 minutes — used by every existing
experiment config, originally calibrated on GC/YM alone in
`notebooks/04_rsi_event_study_sessions.ipynb`) against ZN/6E's own gap
distribution, given their higher ordinary-sparsity rate above. **Confirmed
unchanged**: ZN's heavier ordinary-sparsity tail still resolves within
~10-15 minutes, leaving only 15 (ZN) / 9 (6E) events in the 15-59-minute
range before the sharply separated ~60-minute halt cluster — the same
near-empty margin that justified 900s for GC/YM. `data.sessions.session_id()`
can be called on ZN/6E with the unmodified value.
