# Canonical Asset and Evidence Path Layout

**Status:** Enforced by the read-only repository validator; production registration remains uninitialized.

## Asset and preview paths

The full `upload_date_local` is authoritative for storage sharding. For an asset uploaded on YYYY-MM-DD:

- Original binary: `assets/YYYY/MM/DD/<asset-id><extension>`
- Preview binary: `previews/YYYY/MM/DD/<asset-id>.<preview-extension>`
- Registry record: `registry/records/YYYY/MM/<asset-id>.json`

The validator requires the original's `stored_filename` to equal
`<asset-id><extension>`, and requires the stored path to match the same full
upload date and Asset ID. Preview paths must use the same date partition and
an Asset ID-prefixed filename.

The DDMM segment in an Asset ID is not used to infer the year. A record's full
`upload_date_local` and project timezone determine the path.

## Audit and operation paths

- Immutable audit event: `audit/YYYY/MM/<event-id>.json`, partitioned by the UTC year and month of `occurred_at`.
- Operation envelope: `operations/envelopes/<operation-id>.json`.

Audit sharding uses UTC, not the project's local timezone. This distinction
matters around midnight and year/month boundaries.

## Integrity behavior

The validator scans managed document roots recursively so misplaced JSON
documents cannot be silently skipped. It rejects a document whose path does
not match its own canonical identity and timestamp. It does not move, rename,
repair, or delete any file.

## Safety boundary

Path validation is read-only. It does not create directories, upload assets,
move objects, initialize registry state, or authorize cleanup. The trusted
storage engine remains responsible for performing verified writes at these
canonical paths.
