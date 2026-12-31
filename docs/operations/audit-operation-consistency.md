# Audit and Operation Consistency

**Status:** Read-only validation contract; production state remains uninitialized.

## Authority model

- An asset record is authoritative for the asset's current lifecycle state and current metadata.
- An operation envelope records the progress and recovery state of one logical mutation.
- An audit event is immutable evidence that an action was recorded.
- None of these documents alone proves that a remote binary exists or has the expected bytes.

The validator must not repair documents, infer a missing event, or rewrite an asset record.

## Cross-document identity

For every asset record with an `operation_id`:

1. The operation ID must be a non-empty stable identifier.
2. The corresponding operation envelope, when present, must identify the same project and operation ID. Its operation type is validated as a non-empty schema field; asset records do not currently carry a separate operation-type field for direct comparison.
3. Audit events that describe the same mutation must carry that exact operation ID.
4. Event IDs must be globally unique within the repository snapshot.
5. Repeated events for one operation are permitted only when their event types/outcomes represent distinct, documented checkpoints; duplicate event IDs are never permitted.

The validator does not require a corresponding audit event for every asset record because a registry commit may succeed while audit append fails. Missing envelopes and audit events are reported as evidence gaps for reconciliation, not treated as automatic registry invalidity and never silently repaired.

## Lifecycle evidence checks

The current read-only consistency report classifies, and never mutates, these conditions:

- Registry record exists, expected audit event exists: recorded state is consistent at the document layer.
- Registry record exists, expected audit event is absent: audit gap; keep the registry authoritative and flag reconciliation.
- Audit event exists, registry record is absent: orphaned evidence; investigate, do not recreate the record automatically.
- Event and record disagree on project or operation identity: conflict; block automated mutation.
- Repeated indistinguishable event-type/outcome checkpoints for one operation: conflict requiring explicit review. Lifecycle operation evidence is additionally checked against the approved transition, expected revision, creator approval, original/preview state, and remote verification checkpoints.

Remote binary presence, byte length and SHA-256 are checked separately by the binary-inventory validator. Lifecycle evidence structure and cross-document consistency—including the immutable operation reason, approval identity, expected revision, original/preview synchronisation, and frozen bulk-result outcomes—are validated in ResourceMason-TS. Provider authentication and the truth of remote-absence claims remain StorageMason-TS adapter responsibilities.

## Report requirements

The read-only validator reports deterministic evidence-gap warnings and rejects identity conflicts, duplicate event IDs, and repeated indistinguishable checkpoints. Warnings identify the operation and the related registry record or event. It does not copy credentials or private payloads.

## Quota and deletion interaction

Active and Trash records continue to count primary and preview bytes. Permanently deleted records count zero only after remote deletion has been independently verified and the authoritative registry transition has been committed. An audit gap does not authorize repeating remote deletion.

## Safety boundary

No production registration, operation envelope, asset record, audit event, binary, preview or quota reservation is created by this contract. Validation remains read-only. Any future repair command requires a separate explicit approval workflow, actor identity, evidence capture and compare-and-swap protection.


## Approved lifecycle evidence validation

The approved L1–L8 contract is recorded in
`docs/operations/lifecycle-evidence-contract.md`. Operation envelopes may carry
a `lifecycle_evidence` object validated against
`operations/schemas/lifecycle-evidence.schema.json`. The read-only validator
cross-checks operation, project, Asset ID, transition, expected revision,
registered creator approval, original/preview outcomes, and blocking dependents.
A remote-verified checkpoint requires every applicable object to be verified;
an intentionally absent preview must be explicitly represented. Provider
authentication and the truth of provider responses remain StorageMason-TS adapter
responsibilities.
