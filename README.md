# ResourceMason-TS

**ResourceMason-TS is TaleSmith's permanent repository for generated images and user-approved final MP4 videos.**

Its storage capacity is limited to **800 MB (800,000,000 bytes)**. The repository is intentionally narrow: it stores images used by the video pipeline and final approved MP4 deliverables. It is not a general-purpose asset bucket, a temporary render workspace, or an audio repository.

## 1. Role in the TaleSmith pipeline

The intended production flow is:

1. **HATS Director** interprets the story and production decisions, then issues instructions for the required image and audio generation.
2. **Image generation** produces the story visuals. The generated images are registered and stored in ResourceMason-TS.
3. **StereoMason** — SpeechMason-TS, SfxMason-TS, and BgmMason-TS — generates video-specific speech, sound effects, and background music from the Director's instructions.
4. **Temporary working storage** holds generated audio and intermediate working files only for the active production/render workflow. StereoMason does not require a separate permanent storage repository.
5. **VideoMason-TS (VMTS)** receives the images from ResourceMason-TS and the temporary audio assets from StereoMason. VMTS applies the requested edits, synchronises and assembles the material, performs video processing, and exports the final MP4.
6. The final MP4 is submitted for **user approval**. Once approved, the final MP4 is stored in ResourceMason-TS and temporary working assets are cleared.

If a render is rejected, the pipeline may reuse the already-registered images and regenerate or revise only the required temporary audio/render work. It must not create duplicate image records for unchanged images.

## 2. What ResourceMason-TS stores

### Permanent assets

- Generated story images intended for the production.
- Final MP4 videos that have received user approval.
- The metadata, registry records, integrity information, and audit evidence required to identify and trace those stored files.

### Explicitly out of scope

- Speech, voice tracks, sound effects, and background music.
- Audio model weights or downloaded audio-generation models.
- Temporary audio, intermediate renders, conversion files, scratch files, and unapproved MP4 exports.
- A separate StereoMason storage system or permanent StereoMason asset library.
- Generic storage-engine functionality.

Temporary production files belong in bounded working storage used by the active pipeline. They are not to be retained in ResourceMason-TS. After the user approves the final output and the approved MP4 has been safely stored, temporary working assets must be cleaned up. Cleanup must not remove the registered source images or the approved final MP4.

## 3. Capacity policy

The hard storage ceiling is **800 MB (800,000,000 bytes)**.

- **700 MB:** issue the first capacity warning.
- **750 MB:** issue the second capacity warning.
- **800 MB:** block new permanent asset writes and prevent a new production run from being admitted if its required stored output cannot fit.

Capacity checks must account for the actual bytes already stored and the estimated size of incoming images and final MP4 files. A run must not be admitted merely because current usage is below 800 MB; the estimated permanent assets must also fit within the remaining capacity.

Temporary working storage is separate from this 800 MB permanent repository allowance. It must have its own limits and cleanup lifecycle and must not be used to evade the ResourceMason-TS quota.

## 4. Ownership boundaries

| Component | Responsibility |
|---|---|
| HATS Director | Story interpretation, production decisions, and generation instructions. |
| Image-generation component | Produces the required story images. |
| StereoMason | Generates video-specific speech, SFX, and BGM; hands temporary audio assets to VMTS. |
| VideoMason-TS (VMTS) | Edits, synchronises, assembles, processes, and exports the final MP4. |
| ResourceMason-TS | Permanently stores generated production images and user-approved final MP4s, with their records and integrity metadata. |
| Temporary working storage | Holds transient audio and intermediate production files until approval/cleanup. |

ResourceMason-TS must remain project-specific. It must not absorb the generation, audio-mixing, video-editing, or temporary-workspace responsibilities of the other components.

## 5. Repository layout and record responsibilities

The established roots remain:

- `assets/` — permanent generated/source image binaries and approved final MP4 deliverables.
- `previews/` — only retained previews/derivatives that are explicitly part of the approved permanent asset record; temporary render previews must remain outside this repository.
- `registry/schemas/` — authoritative record schemas.
- `registry/records/` — project asset records.
- `registry/indexes/` — derived/searchable indexes.
- `registry/state/` — project registration and durable Asset ID allocation state.
- `audit/` — append-only audit evidence.
- `operations/envelopes/` — operation envelopes and lifecycle evidence.
- `operations/manifests/` and `operations/bulk-results/` — frozen bulk-operation targets and outcomes.
- `docs/` and `tools/` — contracts, documentation, validators, and tests.

Asset IDs follow `PROJECT-STORY-PURPOSE-TYPE-DDMM.SERIAL`. The DDMM segment represents the upload/registration date. Complete timestamp and timezone-aware upload date belong in registry metadata. Issued IDs are never reused, including after permanent deletion. Image records and final MP4 records must retain stable project/story linkage and traceable integrity metadata.

## 6. Lifecycle and approval rules

- Generated images are registered as permanent production assets when accepted into the production asset set.
- Unapproved MP4 exports remain temporary and must not be registered as permanent final deliverables.
- The final MP4 becomes a permanent ResourceMason-TS asset only after user approval.
- Temporary audio and intermediate working files are cleared after approval and successful final-MP4 storage.
- Cleanup must never delete registered source images or the approved final MP4.
- A failed export, failed upload, or failed integrity verification must not trigger deletion of the only valid copy.
- Permanent deletion of stored images or approved MP4s requires the authorised lifecycle process and must preserve required tombstones, audit evidence, and non-reusable Asset ID history.

## 7. Operational status and change control

The repository's validators and persisted records must be treated as evidence of the checks they actually perform; they must not be described as proof of runtime behaviour that has not been implemented or tested. Production registration, live asset population, and pipeline integration remain gated by their respective implementation and approval steps.

This README is the **current operating summary**. The detailed historical plan and completion checklist below are retained as an archive so they can be reviewed and revised later. Where archived wording conflicts with this current summary — especially references to permanent audio storage, temporary assets in ResourceMason-TS, or StorageMason-TS ownership of this repository's 800 MB quota — the current operating summary above takes precedence.

---

# Historical plan and completion checklist (archived 2026-12-31)

> Historical reference preserved for future review. It records earlier approved assumptions and implementation checkpoints. It is not the current storage policy. Reconcile or revise it before using it as an implementation specification.

# Historical plan and completion checklist (archived 2026-12-31)

> Historical reference preserved from the former `plans` file. The current approved operating contract above takes precedence wherever older text conflicts with it.

# ResourceMason-TS — Approved Plan & Completion Checklist

**Repository:** `TasavvurSmith/ResourceMason-TS`  
**Purpose:** TaleSmith-specific asset repository, authoritative metadata/registry, and evidence store.  
**Status basis:** Historical merged milestones are recorded separately from the current implementation review. A merged PR or green CI run does not, by itself, prove that every requirement in the approved checkpoint is implemented.



## 0. Current progress snapshot — 2026-12-29

**Estimated overall ResourceMason-TS delivery: 90% complete.** This is a milestone/scope estimate, not a line-of-code metric. It includes the ResourceMason-TS repository foundation plus the remaining production-readiness and TaleSmith integration gates. The read-only ResourceMason-TS repository foundation itself is **100% complete**.

| Workstream | Completion | Evidence / remaining boundary |
|---|---:|---|
| Repository structure, schemas, registry contracts | 100% | Eight schema documents parse; required roots and layout are validated. |
| Asset identity, allocation-state validation, binary inventory and integrity | 100% | Read-only validators and positive/negative fixtures are in place; runtime serial issuance remains in StorageMason-TS. |
| Lifecycle, dependency, bulk-manifest and audit evidence validation | 100% | Read-only evidence and cross-document checks are implemented; runtime execution/authenticity remains in StorageMason-TS. |
| Documentation and repository consistency review | 100% | PR #20 merged; layout workflow passed on its branch head. |
| Production project registration / initial state | 0% | Intentionally uninitialised; requires its separate approval and runtime gate. |
| TaleSmith end-to-end integration | 0% | Separate integration milestone; not part of the read-only repository foundation. |

The 90% overall figure is a rounded planning estimate: all repository-foundation work is complete, while production initialisation and application integration remain deliberately gated. It must not be read as “90% of production runtime is implemented”; runtime enforcement is owned by StorageMason-TS and is tracked separately.

**Latest main commit:** `e33eef94347600e00746a0258f29cdad796b9b734f201dcd394adb5caa6218b7` (PR #20). The PR-head layout validation passed. The main-branch layout workflow triggered after merge and was queued at the time of this update; confirm its final result before treating main-head CI as fully green.

**Latest implementation updates (2026-12-29):** PRs #1–#5 remain merged with their recorded milestones. PR #8 merged as `e12b4693f17d37a4d4049bf8097a715992effe61066e62decb996b0ac7bebb8e` (dependency catalogue/graph validation); PR #9 merged as `389c3272792c36b38ff3b4ae6902da32ca3e344fd9383cf8fdfdc7eb69040eb1` (lifecycle evidence schema and cross-document validation); PR #10 merged as `8498d18d0ee353ffd6c372aede80a14cbd3b3b01baa8e85f7101dbe2c22c136f` (frozen bulk manifests and per-asset binding); PR #11 merged as `ed1ea96ea08a2f2084667e53f027bb15eeb9ef199e2d930715df928ef703b270` (blocking dependents block every lifecycle transition); PR #13 merged as `f31e8720dbab24637b75a5fcde4f3d8787682f0ee6729caffe1b0b135f1e9e0d` (aggregate bulk-result reconciliation); PR #15 merged as `c8dd9cb28f8e1e61e987b50ec5f60d74e339401e1af3685a847b2450628641ef` (managed metadata-tree safety); PR #16 merged as `1ff112bebcf151f9aec04e9661c9e60fe2a34bebbcd074eeb7e98448240cb5a2` (foundation completion review); PR #17 merged as `21f5a883d5c66edcd73ba83a5b01d53195f1cbf9fdb4bd2738d5a9003e3c487a` (required immutable lifecycle operation reason). Latest applicable CI passed before PR #17 merged; main-branch registry validation also passed on the final documentation-reconciliation commit `fd9e88d2`. PR #18 was a stale duplicate of the already-merged bulk-manifest work and was closed without merging. PR #20 merged as `e33eef94347600e00746a0258f29cdad796b9b734f201dcd394adb5caa6218b7` (stale checklist references corrected; repository-layout diagram aligned with actual roots). PR #20 head layout CI passed; post-merge main layout CI was queued at the time of this update. Provider authentication, runtime CAS/idempotency/recovery, production initialisation, and TaleSmith integration remain separate gates.

---

## 1. Approved architecture and boundaries

### ResourceMason-TS owns
- Actual TaleSmith assets and their previews.
- Authoritative asset records and registry schemas.
- Project registration and durable asset-ID allocation state.
- Registry indexes.
- Audit events and operation envelopes/evidence.
- Project-specific validation, reconciliation, and documentation.

### StorageMason-TS owns
- Reusable, project-agnostic storage engine and storage contracts.
- Generic allocation and guarded mutation mechanisms.
- Quota enforcement and storage-operation orchestration.
- Reconciliation mechanisms and trusted host/process security.

### TaleSmith owns
- Application-level workflows and user-facing behaviour.
- Integration with the reusable StorageMason-TS engine and ResourceMason-TS project data.

**Boundary rule:** Do not move TaleSmith-specific production data or assumptions into the reusable StorageMason-TS engine. Do not turn ResourceMason-TS into a generic engine repository.

---

## 2. Approved asset identity rules

- Asset IDs follow the approved project/story/purpose/type/date/serial structure:
  `PROJECT-STORY-PURPOSE-TYPE-DDMM.SERIAL`
- The `DDMM` segment represents the asset's upload/registration date, not the original file-creation date.
- Store the complete upload date and timestamp in registry metadata.
- Serial allocation is scoped by the approved story/shared scope, purpose, file type, and upload date.
- Allocation state must preserve durable high-water marks. An issued ID must never be reused, including after Trash or permanent deletion.
- Original asset and preview identity/lifecycle must remain linked and consistent.

---

## 3. Approved repository layout

The repository must retain the project-specific roots and their intended roles:

- `assets/` — primary binary assets.
- `previews/` — preview/derivative binaries.
- `registry/schemas/` — asset-record schema.
- `registry/records/` — authoritative asset records, using canonical date-sharded paths.
- `registry/indexes/` — derived/searchable indexes.
- `registry/state/` — project registration and durable allocation state.
- `audit/` — append-only audit evidence and schemas.
- `operations/envelopes/` — operation envelopes/evidence and schemas.
- `operations/manifests/` — immutable frozen bulk/date-scoped lifecycle manifests.
- `operations/bulk-results/` — current aggregate and per-asset outcomes for a frozen manifest.
- `docs/` — repository, contract, and operational documentation.
- `tools/` — validators and automated tests.

Directory placeholders are intentional. Do not create fake production assets, fabricated asset records, or initialized production state merely to make the folders look populated.

---

## 4. Checkpoint history and current status

Legend:
- [x] = historical milestone recorded as merged/completed.
- [ ] = remaining, or current implementation still needs verification/correction.
- A historical [x] does not override a current defect found during review.

### Foundation and repository structure
- [x] Loops 001–003: repository foundation/layout milestones recorded as completed.
- [x] Loop 002 — Repository Layout Validation; PR #3 merged.
- [x] Revalidate the current layout implementation for nested records, canonical date paths, binary roots, and symlink rejection; broader lifecycle/path edge-case coverage remains open.
- [x] Keep all required directory roots and placeholders; no production data was added.

### Project registration
- [x] Loop 004 — Registration schema validation; PR #7 merged.
- [x] Correct stale repository-owner references using verified repository metadata (`TasavvurSmith/ResourceMason-TS`).
- [x] Validate any present project-registration state document against its schema and enforce the approved invariants; the production registration remains intentionally absent.
- [x] Enforce required paths, project identity/code, timezone, catalogue, chronology, and quota constraints when a registration document is present.

### Asset identity and allocation
- [x] Canonical Asset ID format and upload-date semantics approved.
- [x] Durable allocation/high-water-mark approach approved.
- [x] Verify that nested, date-sharded records are discovered and checked.
- [x] Enforce duplicate IDs/path claims, allocation-scope matching, positive serials, and durable high-water coverage; the serial issuance/no-reuse mutation remains a StorageMason-TS responsibility.
- [x] Verify timezone-aware upload timestamps, local-date conversion, DDMM consistency, and record chronology.

### Binary inventory, quota, and integrity
- [x] Loop 008 — Binary inventory/quota/integrity milestone recorded as completed. (PR #17 is the later lifecycle-operation-reason change, not the binary-inventory milestone.)
- [x] Hard quota recorded as 800,000,000 bytes.
- [x] Revalidate primary and preview byte-size accounting against actual files and registry metadata.
- [x] Revalidate SHA-256 integrity for primary and preview binaries (including the new `preview_sha256` record field).
- [x] Verify unsafe paths and symlinks are rejected.
- [x] Implement missing-file, orphan-candidate, path-collision, and inconsistent inventory detection; expand dedicated negative fixtures for each case.
- [x] Add quota boundary/over-quota fixtures; the validator enforces the hard limit.

### Lifecycle and dependency consistency
- [x] Lifecycle/dependency milestone recorded as merged in PR #8; dependent-blocking enforcement was completed in PR #11. PR #18 was a stale duplicate and was closed without merging.
- [x] Revalidate Active, Trash, and Permanently Deleted transition evidence and state consistency in the read-only ResourceMason-TS validator. Runtime execution, provider-authenticated object movement/deletion, and recovery remain StorageMason-TS responsibilities.
- [x] Validate the approved transition table, original/preview synchronisation, operation-bound dependency blockers for every lifecycle transition, and incomplete/partial remote outcomes in read-only evidence validation (PRs #9 and #11; registry CI passed). Runtime movement/restoration/deletion remains a StorageMason-TS responsibility.
- [x] Verify preview-size and SHA-256 reconciliation against the actual preview binary.
- [x] Require explicit registered-creator approval and `absent_verified` evidence for every stored object before a permanent-deletion operation can pass ResourceMason-TS evidence validation. Provider-authenticated proof of actual remote absence remains a StorageMason-TS adapter responsibility.
- [x] Preserve the permanently-deleted registry tombstone and keep issued IDs non-reusable as the approved contract; durable serial issuance/no-reuse mutation remains a StorageMason-TS responsibility.

### Lifecycle evidence-contract approval gate

- [x] L1–L8 decisions approved on 2026-12-29 under the user's explicit delegation.
- [x] Normative contract recorded in `docs/operations/lifecycle-evidence-contract.md`.
- [x] L2 dependency classes, blocking-reference resolution, cycle detection, and negative fixtures (PR #8 merged; registry and layout CI passed).
- [x] L1/L3/L4/L5/L6 structural evidence schema and read-only checks: allowed transitions, creator approval bound to registered identity, object evidence, expected revision, original/preview synchronisation, and remote verification classification (PR #9 merged; registry and layout CI passed).
- [x] L8 frozen manifest schema, canonical SHA-256 digest, sorted unique target set, dependency snapshot, and per-asset operation binding (PR #10 merged; registry and layout CI passed).
- [x] Active and Trash blocking dependents block every lifecycle transition (PR #11 merged; registry CI passed).
- [x] Validate a separate bulk-result snapshot against the exact manifest target set and each per-asset operation; derive aggregate success/partial/failure without claiming atomicity (PR #13 merged; registry and layout CI passed).
- [ ] Implement StorageMason-TS runtime enforcement: authenticated creator approval, provider-specific remote proof, compare-and-swap, idempotency, recovery, and append-only audit writes.
- [ ] Keep production initialisation and TaleSmith integration behind their separate explicit gates.

**Boundary:** ResourceMason-TS validates persisted evidence structure and cross-document consistency. It cannot independently authenticate an actor or prove that a remote provider's absence claim is truthful. Existing validators do not execute lifecycle operations or mutate production state.

### Registry, operation, and audit consistency
- [x] Loop 010 — Registry/operation/audit consistency milestone recorded as merged.
- [x] Loop 011 — Operation-audit validator milestone recorded as merged.
- [x] Revalidate operation IDs and project identity across registry records, operation envelopes, and audit events.
- [x] Detect missing evidence and conflicting project identities.
- [x] Keep validation read-only and registry records authoritative; append-only audit immutability is enforced at the storage-engine write boundary.
- [x] Keep validation read-only; no registry rollback or mutation is performed.

### Remaining validation and delivery gates
- [x] Complete ResourceMason-TS read-only lifecycle evidence validation for dependency rules, allowed transitions, creator approval binding, original/preview synchronisation, remote-proof classification, and frozen manifest binding.
- [x] Complete whole-manifest operation-set and aggregate-outcome reconciliation with per-asset operation binding and success/partial/failure aggregation (PR #13 merged; registry and layout CI passed).
- [x] Require a non-empty immutable lifecycle operation reason, included in the request fingerprint, to prevent replay with altered intent (PR #17 merged; main-branch registry validation passed on the subsequent main commit).
- [x] Complete repository-root, managed metadata-tree, schema, registry/state/evidence, lifecycle/bulk, binary, path, allocation, and CI integrity checks (PR #15 merged; registry CI passed).
- [x] Implement durable allocation reconciliation and high-water-mark checks; broaden fixtures for additional allocation edge cases.
- [x] Implement canonical record/asset/preview/evidence path checks and project-timezone upload-date checks; broaden boundary-date fixtures.
- [x] Implement project-registration identity, required-path, timezone, chronology, catalogue, and quota invariants; production registration remains uninitialised.
- [x] Run all current positive and negative tests and inspect actual registry/layout CI logs, including lifecycle/dependency/bulk-manifest fixtures.
- [ ] Only after the above gates pass, consider controlled production initialisation.
- [ ] Keep production assets, production registry records, provider calls, and TaleSmith integration disabled until their explicit later gates are approved.
- [ ] Perform TaleSmith/StorageMason-TS end-to-end integration as a separate milestone.

**Historical-loop note:** Exact individual titles for every one of Loops 001–003 and the precise numbering of some intervening identity/allocation work were not established in the available checkpoint record. This plan deliberately does not invent missing loop numbers or titles.

---

## 5. Current file review — verified status

This section records the current review findings. “Correction needed” means the file is relevant and should be retained, but its current implementation or claims need work.

### Documentation

- [x] `README.md` — relevant and retained.
  - [x] Align its operational summary with the read-only validation scope.
  - [x] Keep the ResourceMason-TS / StorageMason-TS / TaleSmith ownership boundary explicit.

- [x] `docs/repository-layout.md` — relevant and retained.
  - [x] Ensure the described paths and nesting match the actual repository layout and validator behaviour; PR #20 aligned the diagram with the actual `operations/`, `tools/`, schema, and workflow roots.

- [x] `docs/operations/asset-id-allocation-state.md` — relevant and retained.
  - [x] Align the documented allocation scope and high-water reconciliation; serial mutation/no-reuse remains the engine's responsibility.

- [x] `docs/operations/asset-identity-validation.md` — relevant and retained.
  - [x] Align and test ID grammar, positive serials, story/shared marker semantics, upload-date/timezone conversion, and record chronology.

- [x] `docs/operations/audit-operation-consistency.md` — relevant and retained.
  - [x] Implement and test document-layer identity checks, audit-gap/orphan classification, globally unique event IDs, and distinct audit checkpoint handling.
  - [x] Validate lifecycle transition/status/revision consistency, creator-approval binding, object evidence, and remote-absence classification; provider authenticity remains StorageMason-TS responsibility.

- [x] `docs/operations/binary-inventory-validation.md` — relevant and retained.
  - [x] Align primary/preview size and SHA-256 claims with the validator and asset-record schema.

- [x] `docs/operations/canonical-path-layout.md` — relevant and retained.
  - [x] Implement canonical asset, preview, record, audit, and operation paths plus timezone-aware upload-date validation.

- [x] `docs/operations/project-registration-validation.md` — relevant and retained.
  - [x] Replace stale owner references with verified `TasavvurSmith` repository identity.
  - [x] Implement project identity, required-path, timezone, chronology, catalogue, and quota invariants for any present registration document.

- [x] `docs/operations/reconciliation.md` — relevant and retained.
  - [x] Validate allowed lifecycle transitions, creator-approval binding, original/preview synchronisation, remote-absence evidence classification, blocking dependency semantics, and frozen bulk-manifest/result reconciliation. Provider authentication and actual remote operations remain StorageMason-TS responsibilities.

### Schemas — retain and validate

- [x] `registry/schemas/asset-record.schema.json`
- [x] `registry/state/project-registration.schema.json`
- [x] `registry/state/asset-id-allocations.schema.json`
- [x] `audit/schemas/audit-event.schema.json`
- [x] `operations/schemas/operation-envelope.schema.json`
- [x] `operations/schemas/lifecycle-evidence.schema.json`
- [x] `operations/schemas/bulk-manifest.schema.json`
- [x] `operations/schemas/bulk-result.schema.json`

- [x] Validate every schema document, including registry, state, audit, and operation schemas.
- [x] Validate every present state, record, event, and envelope instance; production instances remain uninitialised.
- [x] Add cross-document invariants for identity, operation/audit gaps, allocation high-water marks, canonical paths, dependency graph, lifecycle evidence, and frozen bulk-manifest bindings.

### Validator and test code — reviewed and retained

- [x] `tools/validate_registry.py` — relevant; retain and strengthen.
  - [x] Discover asset records recursively so canonical nested paths are validated.
  - [x] Validate dependency catalogue, blocking reference resolution, cycle detection, and dependent blockers for every lifecycle transition.
  - [x] Validate lifecycle transition/status/revision, creator approval identity, original/preview evidence, remote verification classification, and bulk manifest binding.
  - [x] Validate all registry, state, audit, and operation schema families.
  - [x] Validate present project-registration and allocation state instances.
  - [x] Validate present audit events and operation envelopes.
  - [x] Add cross-document identity and operation/audit evidence-gap checks plus duplicate/self dependency-reference checks.
  - [x] Add canonical path/date/timezone checks.
  - [x] Add primary/preview binary size and SHA-256 checks, missing/orphan detection, and hard-quota accounting.

- [x] `tools/test_validate_registry.py` — relevant; retain and strengthen.
  - [x] Add negative fixtures for nested record path errors and duplicate IDs.
  - [x] Add lifecycle and bulk-manifest fixtures for direct-delete prohibition, approval, creator identity, partial remote verification, dependent blockers, digest tampering, duplicate targets, and exact operation binding.
  - [x] Add negative fixtures for missing audit/envelope evidence classification, orphaned evidence, duplicate event IDs, repeated checkpoints, project identity, timezone, and chronology.

- [x] `tools/test_binary_inventory.py` — relevant; retain and strengthen.
  - [x] Test primary/preview byte-size and hash verification, mismatch rejection, missing previews, and permanently-deleted-object presence/absence.
  - [x] Add missing-preview, orphan-reporting, quota-boundary, and symlink-escape fixtures.

- [x] `tools/test_asset_identity.py` — relevant; retain and strengthen.
  - [x] Cover zero serial, impossible DDMM dates, shared/story marker semantics, and nested record filename scanning.

- [x] `tools/test_asset_allocation.py` — relevant; retain and strengthen.
  - [x] Test durable allocation high-water marks and permit gaps above the highest registered serial.
  - [x] Add allocation-state negative fixtures for duplicate scopes, timezone/chronology errors, missing registration, project-identity mismatch, missing scope coverage, and invalid state instances; actual serial issuance/no-reuse mutation remains a StorageMason-TS engine responsibility. PR #5 merged; latest-head CI passed.

- [x] `tools/test_path_layout.py` — relevant; retain and strengthen.
  - [x] Cover unsafe paths and parent-symlink escape; canonical date-sharded record paths are exercised in registry-validator fixtures.

### CI workflows

- [x] `.github/workflows/registry-validation.yml` — relevant; retain.
  - [x] Run all current registry, binary, identity, allocation, layout, schema, lifecycle/dependency, and read-only consistency checks.

- [x] `.github/workflows/layout-validation.yml` — relevant; retain.
  - [x] Run current canonical layout, binary inventory, managed metadata-tree safety, and lifecycle evidence fixtures.

**CI rule:** A green workflow is evidence only for the commands and assertions it actually ran. It must not be described as proof of checks that are absent from the validator or tests.

### Directory placeholders — retain

- [x] `assets/.gitkeep`
- [x] `previews/.gitkeep`
- [x] `audit/.gitkeep`
- [x] `operations/envelopes/.gitkeep`
- [x] `operations/manifests/.gitkeep`
- [x] `operations/bulk-results/.gitkeep`
- [x] `registry/indexes/.gitkeep`
- [x] `registry/records/.gitkeep`
- [x] `registry/state/.gitkeep`

These placeholders preserve the approved structure. They do not represent production data and should remain unless a deliberate layout change is approved.

---

## 6. Implementation order

1. **Contract and identity correction:** verify repository identity; correct stale owner references; reconcile documentation with approved contracts.
2. **Validator coverage:** fix recursive record discovery; validate all schema families and actual state/record/event/envelope documents.
3. **Integrity and reconciliation:** implement binary hashes/sizes, quota, canonical paths, allocation, lifecycle, and cross-document checks.
4. **Negative test coverage:** add failure fixtures for every invariant, not just happy-path tests.
5. **CI enforcement:** ensure workflows execute the complete test and validation suite; inspect failure logs and rerun after fixes.
6. **Checkpoint sign-off:** mark each requirement complete only when implementation and test evidence support it.
7. **Controlled production initialisation:** separate approval gate; do not fabricate production assets or state.
8. **Application integration:** separate TaleSmith/StorageMason-TS integration and end-to-end validation gate.

---

## 7. Change-control rules

- Preserve the approved architecture unless a change is explicitly reviewed and approved.
- Do not silently weaken a documented invariant to make CI pass.
- If a documented feature is not implemented, either implement it or clearly mark the documentation as planned/not yet enforced.
- Do not mark a checkpoint complete solely because a PR merged or CI is green.
- Keep production data and provider/storage integration disabled until the corresponding gate is explicitly approved.
- Record the evidence for each completed checkpoint: implementation, tests, workflow result, and merged commit/PR.
