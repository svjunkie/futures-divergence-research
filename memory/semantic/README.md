# Semantic memory

What does the project currently believe to be true? (CLAUDE.md Section 12.3)

Every claim here must distinguish: verified fact, working assumption, or
preliminary empirical finding — and should carry provenance (which experiment
or ADR it comes from). Do not promote a single experimental observation into a
general fact.

Files fill in as hypotheses are tested and decisions are made (see
`docs/hypotheses.md`, `docs/experiments.md`). Likely eventual files:
`market-conventions.md`, `glossary.md`.

- [`data-sources.md`](data-sources.md) — vendor/dataset decisions (DataBento
  acquisitions), kept in sync with `docs/data.md`.
- [`databento-api.md`](databento-api.md) — verified behavior of the
  `databento` Python client (batch job states, download semantics, DBNStore
  surface) that isn't obvious from its docs alone.
- [`project.md`](project.md) — durable project-level decisions (e.g. the
  chronological development/holdout split, ADR-0006).
