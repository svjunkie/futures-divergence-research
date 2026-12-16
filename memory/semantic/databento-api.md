# DataBento API

What the project has verified about the `databento` Python client's actual
behavior (as opposed to documentation-derived assumptions). See CLAUDE.md
Section 12.3. Based on `databento==0.84.0`, verified via package
introspection and real batch-job usage.

## Verified facts

### Batch job states

* Valid job states: `received`, `queued`, `processing`, `finalizing`,
  `done`, `expired`, `purged`. There is **no `error` state** — passing
  `states="...,error,..."` to `list_jobs()` raises
  `BentoClientError: 400 batch_job_state_invalid`.
* A job that can't be fulfilled surfaces as `expired` (with no
  `ts_process_done`), not a distinct failure state. Treat
  `{done, expired, purged}` as terminal when polling.

### `batch.download()` is not scoped by `output_dir`

* `client.batch.download(job_id, output_dir)` downloads **all** files
  belonging to the job on every call, regardless of `output_dir` — there is
  no symbol/file filter parameter. Calling it once per symbol (pointing at
  different `output_dir`s) duplicates the *entire* job's output into each
  directory rather than partitioning it. This produced real duplicated,
  mislabeled local data on the first run of `notebooks/00c_databento_download.ipynb`.
* Correct pattern: download once into a single job-scoped staging
  directory, then sort files afterward using each file's own recorded
  metadata (not the directory you happened to download into).

### Job downloads mix data files and sidecar files

* Alongside the actual `.dbn`/`.dbn.zst` data files, a batch job's
  downloaded output includes non-data sidecar files: `manifest.json`,
  `condition.json`, `symbology.json`, and a checksums file. These are
  useful provenance metadata but are not readable by `DBNStore`.
* `DBNStore.from_file()` on a non-DBN file raises
  `BentoError: Could not determine compression format of <name>` — filter
  to filenames ending in `.dbn`/`.dbn.zst` before passing anything to
  `DBNStore`.
* Symbol/date should be read from a file's own DBN metadata
  (`DBNStore(...).symbols`, `.start`), not parsed from the filename or
  trusted from directory placement — directory placement can be wrong if
  the download step has a bug (see above).

### Useful `DBNStore` surface

* `.symbols` — distinct symbols present in the file.
* `.start` — first record's timestamp (`pd.Timestamp`); usable for
  year-partitioning without parsing filenames.
* `.mappings` — instrument_id -> raw_symbol mapping over time (an
  alternative/complement to a separate `symbology.resolve()` call).
* `.to_parquet(path, ...)` — normalizes directly to Parquet.

### Symbology resolution

* `client.symbology.resolve(dataset, symbols, stype_in, stype_out, start_date, end_date)`
  returns the continuous-symbol -> underlying-instrument mapping over a
  window — the call for recording contract-roll mappings (CLAUDE.md
  Section 4.4), independent of whether any data has been downloaded yet.

### Cost estimation is free

* `client.metadata.get_cost(...)` only prices a request; it does not
  transfer data or incur cost. Confirmed via
  `notebooks/00_databento_cost_estimates.ipynb`.

## Working assumptions

* Re-downloading an already-completed job's output via `batch.download()`
  does not re-bill — the job itself is paid for at submission, and
  download is just fetching already-produced files. Not independently
  confirmed against DataBento's billing docs; consistent with typical
  batch-processing billing (pay at submission, not per download), but
  worth verifying if a large duplicate download is ever needed.

## Provenance

Discovered building/debugging `notebooks/00c_databento_download.ipynb` and
`src/trading_research/data/databento.py` — package introspection
(`databento==0.84.0`) plus two real errors encountered running the download
notebook against a live batch job (`GLBX-20260821-SJMD6WHSAP`).
