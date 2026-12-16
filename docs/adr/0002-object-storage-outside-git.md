# 0002: Keep canonical market data outside Git, in Cloudflare R2

## Status

Accepted — 2026-08-20

## Context

Market data (Databento downloads, curated Parquet, features) is large,
binary, and grows over time. Git is not designed for this and per Section
2.5/5, data must never live in the repository. The project needs a durable,
cloud-backed canonical location, with a fast local SSD cache for active work.

## Decision

Use Cloudflare R2 as the canonical object store for market data. Local disk
(`TRADING_CACHE_DIR`) is a disposable cache, not the source of truth. The
provider is isolated behind configuration (`configs/data.yaml` +
`TRADING_DATA_URI`/`R2_*` env vars in `.env`), not hardcoded into research
code, so the provider could be swapped later without an ADR reversal — see
Revisit conditions.

## Alternatives considered

- **AWS S3**: equally viable technically; R2 was chosen primarily for lower/
  zero egress costs, which matters for a research workflow that repeatedly
  re-reads large historical datasets.
- **Local disk only**: no durability/backup, doesn't scale past one machine,
  risk of silent data loss.

## Consequences

- All storage-touching code must go through `src/trading_research/data/storage.py`
  (or equivalent), never assume a specific provider's SDK quirks beyond that
  boundary.
- Requires an R2 account, bucket, and API tokens (`R2_ACCOUNT_ID`,
  `R2_ACCESS_KEY_ID`, `R2_SECRET_ACCESS_KEY`) before Step 6 (data download) can
  proceed.
- Credentials must never be committed; only `.env.example` (empty placeholders)
  is tracked.

## Revisit conditions

Revisit if R2's S3-compatibility gaps cause friction with Databento tooling or
Polars/DuckDB's S3 integrations, or if egress/cost patterns change materially.

## References

- CLAUDE.md Section 2.5, Section 5, Section 15
