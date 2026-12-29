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
2. The corresponding operation envelope, when present in a future initialized repository, must identify the same project and operation type.
3. Audit events that describe the same mutation must carry that exact operation ID.
4. Event IDs must be globally unique within the repository snapshot.
5. Repeated events for one operation are permitted only when their event types/outcomes represent distinct, documented checkpoints; duplicate event IDs are never permitted.

The initial validator does not require a corresponding audit event for every asset record because existing design permits a registry commit to succeed while audit append fails. That state must be reported for reconciliation, not silently rejected or repaired.

## Lifecycle evidence checks

A future consistency report should classify, not mutate, these conditions:

- Registry record exists, expected audit event exists: recorded state is consistent at the document layer.
- Registry record exists, expected audit event is absent: audit gap; keep the registry authoritative and flag reconciliation.
- Audit event exists, registry record is absent: orphaned evidence; investigate, do not recreate the record automatically.
- Event and record disagree on project or operation identity: conflict; block automated mutation.
- Multiple incompatible lifecycle events claim the same operation: conflict requiring explicit review.

Remote binary presence, byte length and SHA-256 require independent provider evidence and are outside JSON-only validation.

## Report requirements

When implemented, the read-only report should include the exact document paths, asset/operation/event IDs, classification and reason. It must avoid copying credentials or private payloads. Output ordering should be deterministic so CI results are reproducible.

## Quota and deletion interaction

Active and Trash records continue to count primary and preview bytes. Permanently deleted records count zero only after remote deletion has been independently verified and the authoritative registry transition has been committed. An audit gap does not authorize repeating remote deletion.

## Safety boundary

No production registration, operation envelope, asset record, audit event, binary, preview or quota reservation is created by this contract. Validation remains read-only. Any future repair command requires a separate explicit approval workflow, actor identity, evidence capture and compare-and-swap protection.
