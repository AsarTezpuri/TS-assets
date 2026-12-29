# TS-assets

TaleSmith project assets and authoritative asset registry.

## Repository layout

See [docs/repository-layout.md](docs/repository-layout.md) for the directory structure, data ownership boundaries, sharding rules, registry responsibilities, and project-registration document contract.

## Ownership boundary

- This repository contains TaleSmith-specific assets and project data.
- The reusable storage engine and its implementation live in [pawn-storage](https://github.com/codistic-pawn/pawn-storage).
- No production assets, project configuration, or registry records have been initialized yet.

## Operational validation

Read-only registry, audit, operation, Asset ID, timezone, canonical paths, and binary integrity
checks, including project registration and durable serial allocation, are documented under
[docs/operations](docs/operations/). Production registration and asset records remain
uninitialized until the trusted storage-engine initialization workflow is approved and
implemented.
