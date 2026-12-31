# Project Registration Validation Contract

**Status:** The registration schema is validated on every run. Project-specific registration invariants are enforced when a production registration document is present; production registration remains intentionally uninitialised.

## Fixed repository identity

This repository is the TaleSmith project asset repository. Its registration
must identify:

- project ID: `talesmith`;
- project code: `ts`;
- repository owner: `TasavvurSmith`;
- repository name: `ResourceMason-TS`;
- default branch: `main`.

A copied registration document from another project or repository is rejected.

## Required repository directories

The registration must declare and the checked-out repository must contain
these directories:

- `assets/`
- `previews/`
- `registry/records/`
- `registry/indexes/`
- `registry/state/`
- `audit/`
- `operations/envelopes/`

Required paths must be safe repository-relative POSIX directories. Symlinked,
missing, or non-directory paths are rejected. The workflow preserves empty
directories with `.gitkeep` placeholders; this does not initialize production
state.

## Project code catalogues

Every asset's purpose code and file-type code must:
1. match the corresponding Asset ID segment;
2. match the asset record field; and
3. appear in the project's registered allowed-code catalogue.

Changing a catalogue does not retroactively rewrite Asset IDs. Previously
issued IDs remain permanent.

## Time and chronology

- The registered timezone must resolve to an IANA timezone.
- Registration `created_at` and `updated_at` must be timezone-aware.
- `updated_at` cannot precede `created_at`.
- The registered hard quota and warning thresholds remain exactly
  800,000,000, 700,000,000 and 750,000,000 bytes respectively.

## Safety boundary

Registration validation is read-only. It does not create the registration
document, enable project writes, initialize allocation counters, create
assets, or change quota policy. Production initialization remains gated on
the trusted-host security and storage-engine workflow.
