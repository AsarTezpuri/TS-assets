# Durable Asset ID Serial Allocation State

**Status:** Version-1 project-state schema and read-only consistency validation; no production allocation state is initialized.

## Allocation scope

A serial high-water mark is scoped by the complete tuple:

- Story/shared scope kind and story code;
- purpose code;
- file-type code;
- full local upload date (YYYY-MM-DD) in the registered project timezone.

The compact DDMM segment in an Asset ID is not sufficient to identify a year or an allocation scope.

## Durable high-water mark

Each allocation entry records:

- the exact scope tuple;
- `last_issued_serial`, a positive integer;
- `last_issued_at`, the timestamp of the most recent serial reservation;
- `last_operation_id`, the stable logical operation that made that reservation;
- entry creation/update timestamps and revision.

The allocation document has its own project identity, revision, creation/update timestamps and collection of scope entries.

## No-reuse rule

The high-water mark advances when a serial is durably reserved, before the binary upload is attempted. Once issued, a serial is never decremented or reused.

- Failed uploads may leave gaps; gaps are valid.
- A later allocation uses a strictly higher serial.
- Serial values are never truncated or wrapped at 9999.
- Deleting or permanently deleting an asset never frees its serial.
- A record's serial must not exceed the corresponding allocation high-water mark.
- Every registered asset record must have a matching allocation scope.
- Allocation state may contain a higher serial than the highest surviving record because failed or abandoned operations can consume serials.

The generic reservation algorithm, compare-and-swap persistence and mutation coordination belong to `StorageMason-TS`. ResourceMason-TS owns the project-specific allocation document and schema.

## Reconciliation and concurrency

Allocation state is authoritative for serial non-reuse. Asset records provide evidence of registered IDs; audit events provide immutable operation evidence.

A write conflict or ambiguous response must be reloaded and reconciled against the same operation ID and exact scope. Never issue a replacement serial merely because the previous response was lost. The mutation guard and durable compare-and-swap behavior remain engine responsibilities; this schema does not create a distributed lock.

## Initialization boundary

The schema and validator do not create `registry/state/asset-id-allocations.json`, initialize counters, reserve IDs, or authorize production writes. The document is created only by the approved trusted-host initialization and allocation workflow.
