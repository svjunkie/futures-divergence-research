# AGENTS.md

Operating agreement for any agent (human or AI) working in this repository.
CLAUDE.md is the full, authoritative specification — read it first. This file
is a shorter operational summary for quick reference and for tools that read
`AGENTS.md` by convention.

## What this is

A research environment for testing short-horizon futures trading hypotheses
(initially GC vs. YM divergence + RSI) with reproducible, statistically
defensible methods. The goal is to find out whether an effect is real, not to
produce an impressive-looking backtest. See CLAUDE.md Sections 1 and 17.

## Non-negotiables

- **Falsify before optimizing.** Event study → controls/falsification →
  simple models → execution simulation → optimization, in that order.
  (ADR-0005)
- **Raw data is immutable**, and market data never goes in Git. (Sections
  2.4–2.5)
- **Features compute information; signals make decisions.** Don't blend the
  two. (ADR-0004)
- **Document a hypothesis before looking at results.** Keep rejected
  hypotheses. (Section 2.7, `docs/hypotheses.md`)
- **Chronological/walk-forward evaluation only** — no random train/test
  splits on this kind of time series. (Section 2.8)
- **No premature infrastructure.** Don't reach for Spark/Kafka/MLflow/etc.
  until an observed limitation requires it. (Section 2.9)

## Where things live

| What | Where |
|---|---|
| Full spec | `CLAUDE.md` |
| Hypotheses (including rejected) | `docs/hypotheses.md` |
| Methodology checklist | `docs/methodology.md` |
| Experiment log | `docs/experiments.md` |
| Architectural decisions | `docs/adr/` |
| Reusable calculations | `src/trading_research/{data,features,signals,backtest,validation}/` |
| Experiment configs | `configs/experiments/*.yaml` |
| Ephemeral scratch/current task state | `.agent/working/` (gitignored) |
| Compact records of what was tried | `memory/episodic/` |
| Current project beliefs (with provenance) | `memory/semantic/` |
| Recurring procedures | `skills/` |

## Authority order when sources conflict

Executable code/config → accepted ADRs → approved skills → semantic memory →
episodic memory → working memory. A conflict between code and an accepted ADR
is a bug, drift, or grounds for a new ADR — not a reason to guess. (Section 14)

## Before starting non-trivial work

1. Check `docs/adr/` for a relevant accepted decision.
2. Check `docs/hypotheses.md` — is this hypothesis already proposed/tested?
3. Check `memory/semantic/` for current project beliefs relevant to the task.
4. New reusable calculations go in `src/trading_research/`, not notebooks
   (Section 2.6).
5. New experiment parameters go in a config file, not hardcoded in a notebook
   cell (Section 8).
