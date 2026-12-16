# Engineering backlog

Low-priority engineering fixes and cleanup, tracked here instead of external
PM tooling. Not for research findings (`docs/experiments.md`) or
architectural decisions (`docs/adr/`) — just known rough edges to revisit
when convenient.

Template:

```markdown
### <short title>

- **Added:** YYYY-MM-DD
- **Priority:** low | medium
- **Area:** <e.g. storage, data, notebooks>

<description of the problem and what fixing it involves>
```

Mark an item done in place (change its heading to `~~title~~` and add a
**Resolved:** date + one-line note) rather than deleting it, so the record
of what's been cleaned up isn't lost.

---

## Open

### Resolve human-readable contract codes for `instrument_id`s

- **Added:** 2026-08-21
- **Priority:** low
- **Area:** data

`docs/data.md` Acquisition 001's `instrument_id` values (e.g. `2017`,
`42008094`) are DataBento/CME's internal ids, not human-readable contract
codes (e.g. `GCQ5`). `notebooks/01_data_exploration.ipynb` Section 5
resolved *why* the ids jump in magnitude partway through the sample (CME's
2023 `SecurityID`-range expansion — see `docs/data.md` and
`memory/semantic/data-sources.md` for the full explanation), but doing so
only required the raw `.dbn.zst` files' locally embedded metadata
(`DBNStore.mappings`), not a live API call, so it didn't need this.

Translating the ids to human-readable codes would need
`client.symbology.resolve(dataset="GLBX.MDP3", symbols=["GC.v.0","YM.v.0"],
stype_in="continuous", stype_out="raw_symbol", start_date=..., end_date=...)`
(see `resolve_contract_mapping` in `src/trading_research/data/databento.py`,
currently called with `stype_out="instrument_id"`) — this requires
`DATABENTO_API_KEY`, which wasn't available in the session that ran the
validation notebook. Not urgent: the ids are already usable as opaque
per-contract provenance keys for everything done so far. Worth doing if a
future notebook/analysis wants to reference specific contract months by
their conventional code.

### Move cloud storage to a simpler file structure
- **Added:** 2026-08-21
- **Priority:** low
- **Area:** storage

`TRADING_DATA_URI` currently points at
`s3://<bucket>/your-bucket-name` — the `your-bucket-name`
segment is a leftover copy-paste artifact from `.env.example`'s placeholder
value (`s3://your-bucket-name`) and shouldn't be part of the path. It should
just be `s3://<bucket>` (bucket root, no extra prefix
segment).

Migration means:

1. Check what's actually been uploaded under the current (wrong) prefix —
   R2 console or `storage.r2_client().list_objects_v2(...)` — before
   deciding whether to move objects or just re-upload.
2. Either move the existing objects up one path level (from
   `.../your-bucket-name/raw/...` to `.../raw/...`) or re-upload from the
   local cache via `storage.upload_tree` — whichever is cheaper given what's
   already up there.
3. Update `TRADING_DATA_URI` in `.env` to drop the extra segment.
4. Delete the old prefix's objects once the new location is confirmed
   correct.

Not urgent — doesn't block current research, just wrong enough to be worth
fixing before it's forgotten.
