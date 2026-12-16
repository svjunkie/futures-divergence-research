# 0001: Use Parquet as the primary analytical storage format

## Status

Accepted — 2026-08-20

## Context

The project needs a storage format for raw, curated, and feature-level market
data that works well with columnar, high-frequency time series and is directly
queryable by DuckDB and Polars without a separate loading step.

## Decision

Use Apache Parquet for all analytical market datasets (raw ingested data,
curated bars, features, events).

## Alternatives considered

- **CSV**: simple but uncompressed, no column pruning/predicate pushdown, slow
  for large 1-second/tick datasets.
- **A database (Postgres/etc.)**: adds operational overhead not justified at
  this stage; not needed for append-mostly analytical workloads.
- **A proprietary binary format**: less portable, weaker tool support.

## Consequences

- Data is compressed, column-prunable, and directly queryable by DuckDB/Polars.
- Portable across local disk and cloud object storage without conversion.
- Requires care with schema evolution across files as features are added.

## Revisit conditions

Revisit if write patterns become highly transactional/point-update heavy, or if
a query pattern emerges that Parquet handles poorly (e.g., frequent single-row
updates).

## References

- CLAUDE.md Section 5.1, Section 15
