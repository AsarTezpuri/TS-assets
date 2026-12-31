# ResourceMason-TS repository layout

## Purpose and ownership

`ResourceMason-TS` is TaleSmith's project-specific asset repository. It owns TaleSmith's original stored assets, preview derivatives, authoritative registry records, project-specific registry state, and audit history.

The reusable storage engine, validation logic, GitHub operations, quota enforcement, and workflow implementation belong in `StorageMason-TS`. This repository must not become a second copy of the engine.

## Logical directory structure

```text
ResourceMason-TS/
├── .github/
│   └── workflows/
├── assets/
├── previews/
├── registry/
│   ├── records/
│   ├── indexes/
│   ├── schemas/
│   └── state/
├── audit/
│   └── schemas/
├── operations/
│   ├── envelopes/
│   ├── manifests/
│   ├── bulk-results/
│   └── schemas/
├── docs/
│   └── operations/
├── tools/
└── README.md
```

These are logical paths, not a requirement to pre-create every directory. Date-sharded directories are created only when data is written. Git does not retain empty directories; the initial repository therefore contains only the stable documentation and explicitly tracked root placeholders.

## Directory responsibilities

| Path | Responsibility | Authority |
|---|---|---|
| `assets/YYYY/MM/DD/` | Original TaleSmith assets, stored without silently splitting or transforming the source file | Authoritative file bytes |
| `previews/YYYY/MM/DD/` | Stored preview derivatives such as thumbnails, posters, or other supported preview forms | Derived files; count toward logical quota |
| `registry/records/YYYY/MM/` | Individual asset metadata records, sharded by upload year and month | Authoritative registry |
| `registry/indexes/` | Search/filter indexes built from registry records | Derived and rebuildable; never authoritative |
| `registry/state/` | TaleSmith-specific project configuration and durable allocation/state data required by the registry | Authoritative project state |
| `audit/YYYY/MM/` | Operation and reconciliation history, grouped by year and month | Append-oriented audit history |
| `docs/` | Repository-specific layout and operational documentation | Documentation |

## Path and identity rules

- Asset IDs remain the canonical identity; repository paths are storage locations, not alternate identifiers.
- Original asset paths use the full upload date from registry metadata: `assets/YYYY/MM/DD/<asset-id>.<extension>`.
- Preview paths use the same upload-date partition: `previews/YYYY/MM/DD/<asset-id>.<preview-extension>`.
- Registry record paths use the upload year and month: `registry/records/YYYY/MM/<asset-id>.json`.
- Audit paths use the operation timestamp's year and month. The DDMM portion of an Asset ID must never be used alone to infer a year or a cleanup date range.
- Filenames and relative paths recorded in metadata must be safe repository-relative POSIX paths.
- Original files are not overwritten in place as a way to revise an asset. A changed source is a separately registered asset with its own Asset ID.

## Registry and consistency boundaries

- A committed registry record is the authoritative metadata for one asset.
- Search indexes are disposable projections and must be rebuildable from authoritative records.
- Project configuration and durable serial/allocation state belong to this repository; generic allocation and validation algorithms belong to `StorageMason-TS`.
- Audit entries record operations and reconciliation outcomes. They must not be treated as substitutes for the current registry record.
- A file is not considered fully registered merely because its bytes exist in `assets/`; the engine's validated commit workflow must verify the file and registry state.
- Uncertain or partially completed remote writes must be marked for reconciliation by the engine rather than silently presented as successful.

## Quota implications

The logical project quota is tracked by `StorageMason-TS`, using verified repository contents and registry state. Active originals, Trash-held assets, and stored previews count toward TaleSmith's logical quota. Permanently deleted assets stop counting only after remote removal has been verified. Derived indexes and Git history are not counted as logical asset bytes; physical repository size remains a separate health metric.

## Deliberately not included in this baseline

This layout document does not create a project configuration, registry schema instance, sample asset, serial counter, generated preview, or production asset. It also does not define Git LFS, external storage, or an alternate backend. Those require their own approved design and implementation work.

## Project registration document contract

The canonical JSON document shape is defined by
[`registry/state/project-registration.schema.json`](../registry/state/project-registration.schema.json).
The expected runtime location is
`registry/state/project-registration.json`; the schema file is kept beside
it, but no live registration document is created by this repository baseline.

The schema is version 1 and rejects unknown top-level and quota-policy fields.
It describes the persisted identity, repository mapping, required paths,
integer-byte quota, timezone, enabled code catalogues, lifecycle status, and
timestamps. Runtime validation and serialization remain in the reusable
`StorageMason-TS` package. The schema is a document contract, not a second
implementation of storage behavior.


The read-only layout workflow checks the schema's exact required field set,
field types, quota structure, status values, code-catalogue patterns, and
repository-relative path constraint. The registry validator additionally
checks IANA timezone validity, timestamp chronology, Asset ID cross-field
consistency, and upload-date conversion. Generic runtime models, guarded
allocation, branch operations, and mutation invariants remain the
responsibility of `StorageMason-TS`.


## Asset record document contract

The canonical schema-version-1 asset record contract is defined by
[registry/schemas/asset-record.schema.json](../registry/schemas/asset-record.schema.json).
It mirrors the strict field set and nested structures of StorageMason-TS's
AssetRecord model. Every field emitted by the runtime serializer is required;
unknown top-level and nested fields are rejected. The schema is a static
document contract only: runtime/domain validation remains in StorageMason-TS.

The schema describes asset identity, project/scope, purpose and file type,
source/stored filenames, MIME type, extension, integer byte size, SHA-256,
upload and lifecycle timestamps, local upload date, repository/preview paths,
duplicate review metadata, dependencies, operation identity and revision.

This adds no live asset record or sample data. Production registry state,
counters, quota reservations, binaries and previews remain uninitialized.


## Immutable audit event document contract

The canonical version-1 audit event shape is defined by
[`audit/schemas/audit-event.schema.json`](../audit/schemas/audit-event.schema.json).
Each event is a separate immutable document partitioned by the UTC event
timestamp under `audit/YYYY/MM/<event-id>.json`. The event identifies its
project, type, actor, operation, outcome, summary and evidence references.

The reusable `StorageMason-TS` store creates event documents without an update
path. A repeated event ID is accepted only when the existing document matches
the attempted event exactly; a content mismatch is an ID collision requiring
review. Audit history is append-oriented and is not a substitute for current
asset registry state. This schema creates no production audit entries.


## Asset identity and binary integrity validation

The read-only registry validation workflow checks Asset ID segments against
project registration and record fields. It verifies that the DDMM segment
matches the full local upload date and that the uploaded timestamp resolves to
that date in the registered IANA timezone. Asset records are not accepted
without project registration.

For each Active or Trash record, the workflow verifies the stored primary
file's exact size and SHA-256 and verifies any declared preview's exact byte
size. It rejects symlinks, unsafe paths, duplicate path claims, and files that
remain present after a permanent-deletion record. It reports unreferenced
managed files for review without modifying them.

The validator is a read-only integrity gate. It does not allocate Asset IDs,
initialize registration or serial counters, upload, repair, move, or delete
production files.


## Durable Asset ID allocation state

The project-specific high-water marks for Asset ID serials are defined by
`registry/state/asset-id-allocations.schema.json`. Allocation scope includes
story/shared scope, purpose, file type, and the full local upload date. A
reserved serial is never reused; failed operations may leave gaps, and the
high-water mark may therefore exceed the serials visible in current records.

The generic allocation and guarded persistence algorithm remains in
`StorageMason-TS`. ResourceMason-TS stores the project-specific allocation state. No
allocation document or production counters are initialized by this schema.


## Canonical date-sharded path enforcement

The registry validator enforces the documented paths for original binaries,
previews, registry records, audit events and operation envelopes. Asset and
registry paths use the full local upload date; audit paths use UTC event
year/month. The DDMM Asset ID segment is never used to infer a year.

See [canonical path layout](operations/canonical-path-layout.md) for the
complete contract and boundary cases.


## Project registration and code catalogues

The validator requires the registration document to identify this TaleSmith
asset repository, declare all core directories, and carry a valid IANA
timezone and monotonic timestamps. Each asset's purpose and file-type codes
must belong to the registered project catalogues as well as match its Asset ID.

The required `operations/envelopes/` directory is preserved in the repository
layout but remains empty until approved host operations are initialized.
