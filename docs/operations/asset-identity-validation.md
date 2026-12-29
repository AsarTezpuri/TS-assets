# Asset Identity and Project Timezone Validation

**Status:** Read-only cross-field validation contract; production registration remains uninitialized.

## Canonical identity

An Asset ID contains five segments:

`PROJECT-STORY-PURPOSE-TYPE-DDMM.SERIAL`

The validator cross-checks each segment against the authoritative asset record and, when a registration document is present, project registration:

- Project code equals the registered project code.
- Story/shared code equals `scope.story_code`.
- `sh` is used exactly when `scope.kind` is `shared`; all other story codes use `story`.
- Purpose and file-type segments equal their corresponding record fields.
- The DDMM segment equals the day and month of the full `upload_date_local`.
- Serial is numeric, at least four digits, and greater than zero (the first issued value is `0001`). It may grow beyond four digits; it is never truncated or wrapped.

Asset IDs remain permanent identities. A changed title or filename does not authorize changing or reusing an issued ID.

## Upload date and timezone

- `upload_date_local` is the full ISO calendar date in the IANA timezone stored in project registration.
- `uploaded_at` must be timezone-aware.
- Converting `uploaded_at` into the registered timezone must produce exactly `upload_date_local`.
- The validator rejects unknown IANA timezones and timestamps without explicit offsets.
- DDMM is only a compact ID segment; the full date and timestamp remain in registry metadata.

## Record chronology

- `created_at` and `updated_at` must be timezone-aware.\n- `updated_at` must not precede `created_at`.
- Registry records cannot be accepted before project registration exists.
- Project identity is checked against the registration document.

## Safety boundary

These checks are read-only. They do not generate Asset IDs, allocate serials, create project registration, mutate counters, repair records, or authorize production writes. Durable allocation state and serial reservation remain the responsibility of the approved storage-engine workflow.
