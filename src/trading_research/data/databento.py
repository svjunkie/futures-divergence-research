"""DataBento batch-download + normalization helpers.

Wraps the `databento` client's batch API (the recommended path for full-
history bulk pulls — see docs/data.md) and DBNStore normalization. Notebooks
orchestrate; this module holds the reusable calls (CLAUDE.md Section 2.6 /
Section 7).
"""

from __future__ import annotations

import time
from collections.abc import Iterable
from pathlib import Path
from typing import Any

import databento as db

ALL_STATES = "received,queued,processing,finalizing,done,expired,purged"
TERMINAL_STATES = {"done", "expired", "purged"}


def get_client() -> db.Historical:
    """Historical client; picks up DATABENTO_API_KEY from the environment."""
    return db.Historical()


def submit_batch_job(
    client: db.Historical,
    *,
    dataset: str,
    symbols: Iterable[str],
    schema: str,
    start: str,
    end: str,
    stype_in: str = "continuous",
) -> dict[str, Any]:
    """Submit a batch download job, split by symbol and by month.

    Splitting by symbol and month keeps each output file's provenance
    (which symbol, which month) obvious from `DBNStore` metadata alone, and
    lets a failed/partial run be resumed without re-requesting everything.
    """
    return client.batch.submit_job(
        dataset=dataset,
        symbols=list(symbols),
        schema=schema,
        start=start,
        end=end,
        encoding="dbn",
        compression="zstd",
        split_symbols=True,
        split_duration="month",
        delivery="download",
        stype_in=stype_in,
    )


def wait_for_job(
    client: db.Historical, job_id: str, *, poll_seconds: float = 30.0
) -> dict[str, Any]:
    """Block until `job_id` reaches a terminal state (done/expired/purged).

    There is no "error" job state in the batch API — a job that can't be
    fulfilled surfaces as `expired` with no `ts_process_done`, not a
    distinct failure state.
    """
    while True:
        jobs = client.batch.list_jobs(states=ALL_STATES)
        matches = [j for j in jobs if j["id"] == job_id]
        if not matches:
            raise RuntimeError(f"job {job_id} not found in list_jobs()")
        job = matches[0]
        if job["state"] in TERMINAL_STATES:
            return job
        time.sleep(poll_seconds)


def download_job(client: db.Historical, job_id: str, output_dir: Path) -> list[Path]:
    """Download all files for a completed job. Idempotent — re-running skips
    files that already exist locally (the underlying client checks size)."""
    output_dir.mkdir(parents=True, exist_ok=True)
    return client.batch.download(job_id=job_id, output_dir=output_dir)


def resolve_contract_mapping(
    client: db.Historical,
    *,
    dataset: str,
    symbols: Iterable[str],
    stype_in: str,
    start: str,
    end: str,
) -> dict[str, Any]:
    """Continuous-symbol -> underlying-instrument mapping over the window
    (CLAUDE.md Section 4.4: record the roll mapping, don't assume it's
    irrelevant)."""
    return client.symbology.resolve(
        dataset=dataset,
        symbols=list(symbols),
        stype_in=stype_in,
        stype_out="instrument_id",
        start_date=start,
        end_date=end,
    )


def data_files(paths: Iterable[Path]) -> list[Path]:
    """Filter a batch job's downloaded files down to actual DBN data files.

    `client.batch.download()` also pulls the job's non-data sidecar files
    (`manifest.json`, `condition.json`, `symbology.json`, `SHA256SUMS`,
    etc.) into the same directory — those aren't readable by `DBNStore`.
    """
    return [p for p in paths if p.name.endswith((".dbn", ".dbn.zst"))]


def symbols_in_file(dbn_path: Path) -> list[str]:
    """Distinct symbols present in a downloaded `.dbn(.zst)` file."""
    return list(db.DBNStore.from_file(dbn_path).symbols)


def normalize_to_parquet(dbn_path: Path, curated_dir_for_symbol: Path) -> Path:
    """Convert one downloaded raw `.dbn.zst` file to curated Parquet.

    Destination is partitioned by year, using the file's own recorded start
    time rather than parsing the filename.
    """
    store = db.DBNStore.from_file(dbn_path)
    year = store.start.year
    out_dir = curated_dir_for_symbol / f"year={year}"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / (dbn_path.name.split(".dbn")[0] + ".parquet")
    store.to_parquet(out_path)
    return out_path
