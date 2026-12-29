# Read-only Binary Inventory Validation

**Status:** Implemented as a read-only validator contract; production registration remains uninitialized.

## Purpose

The registry validator currently verifies JSON schemas, identifiers, lifecycle relationships, safe repository-relative paths, quota arithmetic and audit/operation consistency. Those checks do not prove that a referenced binary exists or that its bytes match the metadata.

The validator implements this read-only integrity layer for every present record. It does not initialize production records or repair the repository.

## Authoritative checks

For every Active or Trash asset record:

1. Resolve `repository_path` beneath the repository root.
2. Require the target to exist as a regular file.
3. Reject symlinks and any resolved path that escapes the repository root.
4. Measure the actual byte length and require exact equality with `size_bytes`.
5. Calculate SHA-256 from the actual file bytes and require exact equality with the record's `sha256`.
6. If `preview_path` is present, apply the same safe-path and regular-file checks and require exact equality with `preview_size_bytes` and `preview_sha256`.
7. Keep primary and preview bytes in logical quota accounting exactly once per record.

The validator must use binary reads and integer byte counts. It must not infer size from filenames, MIME type, Git metadata or text decoding.

For Permanently Deleted records:

- The primary and preview objects must be absent from the checked-out repository snapshot.
- Their former paths remain metadata/evidence only and must not contribute to quota.
- A missing file is not, by itself, proof that a remote deletion was authorized. The lifecycle operation and evidence contract remains independently required.

## Path safety

- Paths are repository-relative POSIX paths.
- Absolute paths, empty segments, `.`, `..`, backslashes, NUL bytes, drive prefixes and `.git` paths remain invalid.
- A path must resolve within the repository root after filesystem resolution.
- Symlinked files and symlinked parent directories are rejected; validation must not follow a link outside the repository.
- A directory is not a valid asset object.
- Two registry records may not claim the same primary or preview path.

## Orphan inventory

The validator may report unreferenced files under managed `assets/` and `previews/` roots as orphan candidates. Orphan detection must be deterministic and read-only.

- An orphan is not automatically deleted.
- An orphan is not automatically registered.
- A file under an explicit non-managed support path is not an asset candidate.
- The report should include exact relative paths and a stable classification, without dumping file contents.

## Validation result

The read-only report should distinguish:
- referenced object verified;
- referenced object missing;
- byte-length mismatch;
- SHA-256 mismatch;
- unsafe path or symlink;
- permanently deleted object still present;
- unreferenced managed file (orphan candidate).

A hard integrity failure blocks acceptance of the repository snapshot. Orphan candidates are reported for creator review and do not authorize cleanup.

## Determinism and scale

- Sort records and filesystem paths before reporting.
- Stream large files in bounded chunks when calculating SHA-256; do not load entire videos into memory.
- Do not modify timestamps, metadata, registry files, audit events, operations or binary objects.
- Tests use temporary directories and synthetic bytes only.

## Acceptance tests for implementation

1. Matching file size and SHA-256 pass.
2. Missing primary file fails.
3. Primary size mismatch fails.
4. Primary SHA-256 mismatch fails.
5. Preview size mismatch fails.
6. Missing preview fails when a preview path is declared.
7. Symlink and path traversal attempts fail, including links escaping the repository root.
8. Permanently deleted records require physical absence and contribute zero quota.
9. Duplicate claimed paths fail.
10. Orphan files are reported deterministically and are never modified.
11. Large-file hashing uses bounded reads.
12. An empty, uninitialized repository remains valid.

## Explicitly out of scope

No asset upload, deletion, repair, registration initialization, quota reservation mutation, remote provider call or production asset creation.
