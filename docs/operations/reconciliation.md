# ResourceMason-TS consistency and reconciliation contract

**Status:** Operational contract baseline; production state remains uninitialized.

## Sources of truth

- Asset bytes are authoritative for the stored original and preview objects.
- The individual registry record is authoritative for current asset identity, status, paths, revision and metadata.
- Project registration and allocation state are authoritative for project identity, repository mapping, policy and serial allocation.
- Audit events are immutable operation evidence, not current state.
- Registry indexes are derived and rebuildable; never use an index to authorize a mutation.

## Registration checkpoints

A successful upload/registration must not be inferred from the presence of bytes alone. The trusted host process must verify each checkpoint and retain its operation identity:

1. Validate project registration and the upload request.
2. Admit the measured size against quota, including active reservations.
3. Reserve the asset identity/serial without reusing an issued ID.
4. Upload original and any required preview bytes.
5. Verify remote paths, byte sizes and SHA-256 values.
6. Persist the canonical asset record with a guarded write.
7. Append the corresponding immutable audit event.
8. Release or settle the quota reservation according to verified committed usage.

A failure between checkpoints is a partial operation, not a successful registration. Do not silently delete evidence or allocate a replacement ID to conceal it.

## Reconciliation procedure

For an uncertain write or interrupted operation:

1. Stop dependent work for that operation; do not launch a duplicate upload, move or delete.
2. Read the latest project registration, reservation ledger, asset record and relevant remote paths.
3. Compare operation ID, asset ID, revision, blob SHA, measured bytes and content hash with the intended operation.
4. Classify the result as committed, not committed, partially completed, or still uncertain.
5. Resume only the missing idempotent step using the same logical operation identity. Any non-idempotent remote action requires a fresh verification first.
6. Append an audit event describing the verified reconciliation outcome.
7. Rebuild affected derived indexes from authoritative registry records.

If the state cannot be proven, leave it unresolved and require operator review. Never infer remote absence from a failed download or transient API error.

## Lifecycle constraints

- Active to Trash requires a passed dependency check and verified moves for the original and stored preview.
- Trash to Active requires verified restored paths for the original and stored preview.
- Trash to Permanently Deleted requires explicit creator approval and verified remote absence of every stored file.
- The tombstone remains in the registry; asset IDs are never reused.
- Active, Trash and stored previews count toward the logical quota. A permanently deleted asset stops counting only after remote deletion is verified.

## Concurrency and security

The reusable engine's mutation queue is process-local. Until distributed coordination exists, production writes must be serialized by one authoritative trusted host process. Browser code and untrusted clients must not receive credentials or call privileged repository mutations directly. Actor attribution must come from the host's authenticated identity boundary, not a caller-supplied label.

## Initialization boundary

This document creates no project registration, counters, reservations, registry records, audit entries, binaries or previews. It does not authorize production operations or activate a storage integration.


## Read-only integrity validation

The repository validation workflow checks every present asset, audit event
and operation envelope against the published Draft 2020-12 schemas. It also
checks project identity, canonical Asset ID fields, the registered IANA
timezone, upload-date consistency, duplicate IDs, path safety, binary integrity,
and document-layer operation/audit evidence gaps and identity conflicts.

For Active and Trash records, the validator verifies that each primary binary
exists as a regular file and matches the recorded byte length and SHA-256.
Declared previews must exist and match their exact `preview_size_bytes` and `preview_sha256`.
Symlinked paths, duplicate path claims, and physically present objects marked
permanently deleted are rejected. Large files are hashed in bounded chunks.

Logical quota accounting includes primary asset bytes and stored preview bytes
for Active and Trash records. Permanently deleted records contribute zero only
when their primary and preview objects are absent from the checked-out
repository snapshot. Unreferenced files under managed `assets/` and
`previews/` roots are reported as deterministic orphan candidates; they are
never automatically registered or deleted. The hard limit remains
800,000,000 bytes.

Validation is read-only. It does not repair records, delete files, initialize
registration or allocation state, or change quota reservations. A failed check
blocks acceptance of the repository change and requires a reviewed correction.


## Durable serial allocation reconciliation

The project-specific allocation document stores one high-water mark per
story/shared scope, purpose, file type, and full local upload date. The
validator requires every registered Asset ID to be covered by a matching
allocation scope and rejects a high-water mark below any issued serial.
Higher high-water marks are valid because failed or abandoned operations may
consume serials; those gaps must never be filled by reusing an old ID.

An ambiguous allocation write must be resolved by reloading the same durable
allocation state and operation identity. Do not allocate a replacement serial
until the previous reservation is conclusively reconciled. This repository
contains the document schema and read-only checks only; compare-and-swap,
single-writer coordination and allocation mutation remain engine responsibilities.


## Dependency reference validation

Dependency kinds use the approved closed catalogue: `blocking`,
`informational`, and `external`. A blocking reference must resolve to an
Asset ID in this repository. Informational and external references are not
traversed as local blocking edges. Unknown kinds and unresolved blocking
references are rejected. Directed cycles in the blocking dependency graph are
reported as conflicts and block automated lifecycle changes for the affected
connected component; the validator never cascades or repairs dependencies.

The validator enforces the dependency catalogue, local blocking-reference
resolution, blocking-cycle detection, and operation-specific blocking-dependent
checks for every lifecycle transition. Lifecycle operation evidence binds creator
approval, immutable operation reason, remote object classifications, expected
revisions, and original/preview synchronisation. Frozen bulk manifests are
validated by canonical digest and exact target/revision binding; bulk-result
snapshots are reconciled against the full manifest target set and per-asset
operation outcomes. Provider authenticity and runtime mutation remain the
StorageMason-TS adapter's responsibility.

## Canonical path reconciliation

The validator requires original assets, previews and registry records to use
the full local upload date and canonical Asset ID filename. Audit events are
sharded by the UTC year/month of `occurred_at`; operation envelopes use their
operation ID as the filename under `operations/envelopes/`.

A misplaced document is an integrity failure, not a cue for automatic file
movement. The creator/host must verify the authoritative metadata and remote
bytes, then perform any approved relocation as a separately tracked operation.

Audit gaps and orphaned audit events are classified as reconciliation warnings;
project/operation identity conflicts and duplicate indistinguishable audit
checkpoints are validation errors. The validator does not infer or recreate
missing evidence. Lifecycle evidence is cross-checked against the authoritative
registry record, registered creator identity, expected revision, object-role
synchronisation, and applicable remote verification classification. The
validator does not itself authenticate provider responses or execute mutations.


## Project registration reconciliation

The registration document must match the fixed TaleSmith repository identity
and declare all required storage, registry, audit and operation-envelope
directories. Asset purpose and file-type codes must be present in its allowed
catalogues. If registration identity, required paths, timezone or chronology
is invalid, the validator blocks acceptance; it never silently rewrites the
registration or broadens a code catalogue.


## Managed metadata tree safety

The read-only validator requires all approved repository roots to exist even before production registration is initialised. Under registry, audit and operation metadata roots it rejects symlinks and unrecognised non-JSON files. JSON documents are validated by their applicable schemas and cross-document rules; .gitkeep placeholders remain permitted. The validator does not follow, repair, move, or delete unsafe metadata paths.
