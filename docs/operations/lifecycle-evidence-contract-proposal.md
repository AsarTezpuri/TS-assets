# Lifecycle Evidence Contract — Proposal for Approval

**Status:** Proposal only — not an approved contract and not enforced by schemas or validators.
**Scope:** ResourceMason-TS registry evidence consumed by StorageMason-TS. This document does not authorize production writes, remote provider calls, or lifecycle operations.

## 1. Existing approved constraints (not new decisions)

The current repository contract already states that:

- The asset record is authoritative for current lifecycle status.
- The supported statuses are `active`, `trash`, and `permanently_deleted`.
- Active → Trash requires a passed dependency check and verified movement of the original and stored preview.
- Trash → Active requires verified restoration of the original and stored preview.
- Trash → Permanently Deleted requires explicit creator approval and verified remote absence of every stored file.
- A tombstone remains in the registry and an issued Asset ID is never reused.
- Active and Trash assets count toward logical quota; a permanently deleted asset stops counting only after remote deletion is verified.
- Audit events are append-only evidence. They do not replace the current registry record.
- A failed download or transient API error is not proof of remote absence.

This proposal does not change those constraints.

## 2. Proposed transition model — confirm or amend

| From | To | Proposed preconditions | Required outcome |
|---|---|---|---|
| Active | Trash | Dependency check passes; actor is authenticated; original and preview (if present) are identified | Both objects are verified at trash destinations; registry revision advances |
| Trash | Active | Restore destinations are available; actor is authenticated | Original and preview are verified at active destinations; registry revision advances |
| Trash | Permanently Deleted | Creator approval is valid and bound to this asset/operation; all stored objects are independently confirmed absent | Tombstone is retained; registry revision advances; quota release is allowed |
| Active | Permanently Deleted | **Not allowed directly** under this proposal | Must first enter Trash and satisfy the deletion gate |
| Permanently Deleted | Any state | **Not allowed** | No resurrection; a new upload receives a new Asset ID |

**Decision L1:** Approve this transition table, or specify permitted additional transitions and their preconditions.

## 3. Dependency policy — exact semantics need approval

The current schema stores dependency entries as `{kind, reference_id}`. It does not define a closed set of kinds or guarantee that every reference points to an asset.

Proposed rules:

1. Each dependency kind must be classified as one of:
   - **blocking** — the referenced object must remain available; moving/deleting the target is blocked while a live dependent exists;
   - **informational** — retained for discovery/context but does not block lifecycle operations;
   - **external** — reference is outside ResourceMason-TS and cannot be resolved by the local asset graph.
2. Only blocking dependencies participate in delete/move blocking.
3. Missing references for blocking dependencies fail closed and require reconciliation; missing informational/external references do not automatically block.
4. Dependency traversal must detect cycles and produce a deterministic affected-asset set.
5. Bulk/date operations must evaluate the full affected set before changing any asset; partial execution must be represented as a partial operation, never reported as success.

**Decision L2:** Approve these classes and fail-closed behaviour, or provide the dependency-kind catalogue and exact deletion semantics. No catalogue is added until approved.

## 4. Creator approval evidence — proposed minimum information

For a destructive transition, approval should be explicit, attributable, and bound to the exact operation. Proposed approval evidence attributes:

- approval identifier;
- project ID and Asset ID;
- operation ID and requested transition;
- authenticated creator/approver identity;
- decision (approve/reject);
- decision timestamp with timezone;
- exact scope (single asset or a fully enumerated bulk set);
- optional reason/comment;
- integrity reference to the immutable approval evidence.

The approval must not be represented solely by a caller-supplied boolean or free-form actor label. Approval for one operation or asset must not be replayable for another.

**Decision L3:** Confirm who qualifies as the creator/approver, whether delegation is allowed, and whether bulk approval is permitted. Confirm the minimum evidence attributes above.

## 5. Remote move/deletion evidence — proposed minimum proof

A remote operation result must distinguish success, failure, and unknown/uncertain. For each original and preview object, proposed evidence should bind:

- object role (original or preview);
- source and intended destination, where applicable;
- provider/repository identity and canonical object path;
- operation ID and Asset ID;
- verified byte length and SHA-256 for a move/restore;
- verification method and result;
- verification timestamp;
- provider response/reference suitable for later audit, without storing credentials.

For permanent deletion, absence must be checked independently for every stored object. A timeout, failed read, permission error, rate limit, or generic 404 without provider semantics is not sufficient by itself. The proof must record the provider-specific absence result and the method used to establish it.

**Decision L4:** Approve the evidence requirements and define which provider responses qualify as authoritative absence. Provider-specific rules belong in the engine adapter, not in this project schema.

## 6. Original/preview synchronisation

Proposed invariant:

- Original and preview are one lifecycle unit when a preview exists.
- A transition is complete only when both objects have reached and been verified in the target lifecycle location/state.
- If one object succeeds and the other fails, the operation remains partial/uncertain; the registry must not claim the target state as fully completed.
- For permanent deletion, the tombstone may be committed only after both original and preview absence are verified.
- If no preview exists, the evidence must explicitly establish that the asset has no preview object.

**Decision L5:** Approve this all-or-nothing logical invariant and decide how partial remote outcomes are represented and recovered.

## 7. Audit checkpoints and ordering

Proposed lifecycle evidence sequence:

1. request accepted / preconditions evaluated;
2. dependency decision recorded;
3. creator approval recorded where required;
4. remote move/restore/delete attempted;
5. each original/preview outcome independently verified;
6. registry transition committed with expected prior revision;
7. final operation outcome recorded.

Events are append-only. The registry record remains the source of current state. An audit gap triggers reconciliation; it does not authorize repeating a non-idempotent remote action.

**Decision L6:** Approve these checkpoints and decide whether the registry commit must occur strictly after all remote verification for every transition, or whether a separately modelled pending state is needed. The current status enum has no pending state.

## 8. Concurrency, idempotency, and recovery

Proposed engine-facing requirements:

- Every transition has a stable operation ID and expected registry revision.
- The registry update uses compare-and-swap or equivalent guarded revision checking.
- Repeated requests with the same operation ID return/reconcile the same logical operation; they do not repeat destructive remote actions blindly.
- A conflicting operation or uncertain remote result blocks subsequent lifecycle mutations for the affected asset until reconciled.
- Evidence and tombstones are retained; IDs are never recycled.

**Decision L7:** Confirm the required conflict behaviour and operation idempotency contract. Implementation belongs primarily in StorageMason-TS; ResourceMason-TS validates persisted evidence.

## 9. Bulk and date-scoped operations

Proposed policy:

- Resolve the complete target set and dependency closure before execution.
- Capture a stable manifest of Asset IDs and expected revisions.
- Require approval to bind to that exact manifest when creator approval applies.
- Report per-asset outcomes and an aggregate partial/success/failure result.
- Never imply atomicity across multiple remote objects unless the provider actually guarantees it.

**Decision L8:** Confirm whether bulk/date-scoped lifecycle operations are supported at all, and if so whether one approval may cover a frozen manifest.

## 10. Approval checklist

No schema or validator changes should be made from this proposal until these decisions are approved:

- [ ] L1 — transition table and direct Active → Permanently Deleted prohibition
- [ ] L2 — dependency classes, catalogue, graph and blocking semantics
- [ ] L3 — creator identity, delegation, bulk approval and persisted approval evidence
- [ ] L4 — remote move/deletion verification and provider-specific absence proof
- [ ] L5 — original/preview synchronisation and partial-outcome recovery
- [ ] L6 — audit checkpoint order and registry commit timing
- [ ] L7 — concurrency, idempotency and conflict handling
- [ ] L8 — bulk/date operation support and approval scope

## 11. Explicit non-authorisations

This proposal does not:

- change existing JSON schemas or status enums;
- create production registration, allocation state, asset records, audit events, operation envelopes, binaries or previews;
- invoke a storage provider or perform remote moves/deletions;
- grant creator approval for any asset;
- mark lifecycle or dependency-graph enforcement complete;
- authorize TaleSmith integration or production initialization.
