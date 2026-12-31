# Lifecycle Evidence Contract

**Status:** Approved normative project contract — 2026-12-29.
**Approval basis:** The repository owner explicitly delegated the L1–L8 decisions to the assistant.
**Scope:** ResourceMason-TS registry evidence consumed by StorageMason-TS. This approval authorizes contract implementation, schemas, validators, and tests only. It does not authorize production writes, remote provider calls, lifecycle operations, production initialisation, or TaleSmith integration.

## L1 — Lifecycle transitions

Allowed transitions:
- `active → trash`: dependency check passes; original and preview (if present) are moved and verified.
- `trash → active`: original and preview are restored and verified.
- `trash → permanently_deleted`: explicit creator approval is valid and every stored object is authoritatively verified absent.
- Direct `active → permanently_deleted` is prohibited.
- `permanently_deleted` is irreversible. IDs are never reused; tombstones remain.

## L2 — Dependencies

Dependency `kind` is a closed class: `blocking`, `informational`, or `external`.
- A blocking reference must resolve to a ResourceMason-TS Asset ID. Any Active or Trash dependent blocks moving/deleting its referenced asset.
- Informational references never block lifecycle changes.
- External references are not traversed locally and cannot prove that a local dependency is absent.
- Unknown kinds and unresolved blocking references fail closed.
- Cycles are reported as dependency conflicts and block automated lifecycle changes for the affected connected component. No automatic cascade is performed.

## L3 — Creator approval

The authenticated creator identity in trusted project registration is the sole approver in v1. Delegation is not supported.
- Permanent deletion requires a distinct approval bound to the exact Asset ID and operation ID.
- Bulk approval cannot replace per-asset/per-operation approval.
- Evidence must include approval ID, project ID, Asset ID, operation ID, transition, authenticated approver identity, decision, timezone-aware timestamp, exact scope, optional reason, and integrity reference.
- Approval evidence is immutable. Caller-supplied booleans and free-form actor labels are invalid.
- A rejection is terminal for that operation ID; a new request requires a new operation ID and fresh approval.

## L4 — Remote evidence

For each original/preview object, evidence binds object role, source/destination where relevant, provider/repository identity, canonical object path, operation ID, Asset ID, verified size and SHA-256 for moves/restores, verification method/result/time, and a provider response reference without credentials.

Authoritative absence requires an authenticated exact-object lookup using the provider's documented absence semantics, with access to the relevant namespace independently established. A generic 404 is insufficient where it can also mean hidden/unauthorised. Timeout, rate limit, permission error, transport failure, or malformed response is `unknown`, never `absent`. A delete request or acknowledgement alone is not proof of absence. Provider-specific proof belongs in the StorageMason-TS adapter; ResourceMason-TS stores the resulting evidence and classification.

## L5 — Original/preview synchronisation

Original and preview form one logical lifecycle unit. The registry remains at its prior status until every applicable object is verified at the target location/state. A partial outcome is recorded as `reconciliation_required` in the operation envelope and must not be represented as a completed registry transition.

Recovery first reconciles actual remote state, then safely completes the intended transition or performs a verified compensating restoration. If no preview exists, evidence explicitly records intentional absence. A permanent-deletion tombstone and quota release are forbidden until every stored object is authoritatively absent.

## L6 — Audit and commit order

No `pending` asset status is introduced. In-progress/partial state belongs in the operation envelope.

Required order:
1. Persist operation as `prepared`.
2. Record dependency and approval decisions.
3. Persist `remote_started` before the provider call.
4. Perform the remote action and verify every applicable object.
5. Persist `remote_verified`.
6. Commit the asset record using the expected prior revision.
7. Persist `registry_committed`.
8. Append the final audit event and persist `audit_committed`.

If audit append fails after registry commit, retain the committed registry state and reconcile the audit gap; never repeat the remote action merely to recreate an audit event. A failure before registry commit leaves the prior registry status authoritative.

## L7 — Concurrency and idempotency

Every mutation carries a stable unique operation ID, expected registry revision, and request fingerprint. Registry writes use compare-and-swap.
- Same operation ID and same fingerprint: return/reconcile the existing logical operation; do not repeat destructive calls blindly.
- Same operation ID with a different fingerprint: reject.
- Conflicting operations: reject.
- Uncertain remote result: block further lifecycle mutations for that asset until reconciliation establishes actual state.
- Never automatically retry a non-idempotent destructive provider call.

## L8 — Bulk and date-scoped operations

Bulk/date-scoped operations are supported as orchestrations of independent per-asset operations, not as atomic transactions. The immutable frozen manifest is separate from a mutable bulk-result snapshot at `operations/bulk-results/{manifest_id}.json`; result revisions are guarded by StorageMason-TS and historical changes are preserved in audit evidence.
- Freeze the complete target set and a full dependency-graph snapshot into a manifest containing Asset IDs, expected revisions, and a manifest digest before execution. Canonical digest input is the manifest JSON object excluding `manifest_digest`, UTF-8 encoded from JSON with lexicographically sorted object keys, no insignificant whitespace (`separators=(',', ':')`), Unicode preserved, and arrays kept in their specified canonical order. `target_assets` is sorted by Asset ID; `dependency_snapshot` is sorted by `(dependent_asset_id, reference_id, kind)`. SHA-256 of those bytes is `manifest_digest`.
- Each asset has its own operation ID and outcome.
- Permanent deletion still requires separate creator approval per asset/operation; no blanket bulk approval.
- Report aggregate success/partial/failure and per-asset evidence. A running result has no final aggregate outcome; a completed result has no pending assets. `success` requires every per-asset operation to reach `audit_committed`; `partial` covers mixed/partial outcomes; `failure` means every target failed before remote execution.
- No asset may be silently omitted after manifest freeze. A stale revision fails that item and requires a new manifest.

## Implementation ownership and safety boundary

- **ResourceMason-TS:** project-specific schemas, persisted evidence shape, read-only validation, fixtures, and documentation.
- **StorageMason-TS:** trusted creator authentication, provider adapters, remote execution, idempotency, compare-and-swap, recovery orchestration, and append-only writes.
- **TaleSmith:** user-facing lifecycle requests; it must not bypass StorageMason-TS.
- ResourceMason-TS validation can verify evidence structure and cross-document consistency, but cannot independently prove a provider claim is truthful.

This contract does not create production records/assets, invoke providers, grant approval for any actual asset, or authorize production initialisation or TaleSmith integration.


Each lifecycle operation evidence record also persists the non-empty operation reason (maximum 1024 characters). The reason is covered by the request fingerprint so an operation ID cannot be replayed with altered intent or audit wording.
