# Architectural Decision Records

ADRs capture significant, deliberate decisions that constrain future work on this
project. See CLAUDE.md Section 13 for governance rules.

Rules:

- ADRs are append-only historical records. Do not silently rewrite them.
- If an accepted decision changes: create a new ADR, mark it as superseding the
  old one, and mark the old one Superseded — but keep its original reasoning intact.
- Only write an ADR for decisions worth constraining future work. Skip trivial
  implementation details.

## Index

| ID | Title | Status |
|----|-------|--------|
| [0001](0001-parquet-for-analytical-storage.md) | Use Parquet as the primary analytical storage format | Accepted |
| [0002](0002-object-storage-outside-git.md) | Keep canonical market data outside Git, in Cloudflare R2 | Accepted |
| [0003](0003-volume-continuous-contracts-v1.md) | Use volume-based continuous futures for V1 exploratory analysis | Accepted |
| [0004](0004-separate-features-from-signals.md) | Separate features from trading signals | Accepted |
| [0005](0005-event-study-before-optimization.md) | Require event-study evidence before strategy optimization | Accepted |
| [0006](0006-chronological-out-of-sample-holdout.md) | Reserve 2025-09-01 onward as an untouched out-of-sample holdout | Accepted |
| [0007](0007-session-scoped-return-windows.md) | Scope trailing/forward return windows to a single trading session | Accepted |
