# mechpacks

Standalone `ModPack` rule-pack registry, conformance fixture suite, and `.mpack` distribution repository for [`mechcore`](https://github.com/qbisi/mechcore).

## Repository Layout

```text
mechpacks/
├── MECHCORE_REV                # Pinned qbisi/mechcore SHA verified by PR/push CI
├── index.json                  # Static pack source index (schema_version: 1)
├── packs/
│   └── <pack_id>/              # Latest version of each pack or rule overlay
│       ├── pack.json           # ModPack manifest
│       ├── data/*.json         # Pure numerical rule shards (no client media)
│       └── compat/*.json       # Optional cross-version aliases & retired cards
├── tests/
│   └── <pack_id>/              # Pinned conformance fixtures (units/mechanics/corpus)
├── scripts/
│   ├── build-index.py          # Validate packs/tests/index.json and upsert releases
│   └── verify-conformance.sh   # Parallel `mechcore --pack ... verify` runner
└── .github/workflows/
    ├── ci.yml                  # PR/push validation + full conformance at MECHCORE_REV
    ├── nightly.yml             # Daily + dispatch conformance against mechcore@master
    └── release.yml             # Deterministic .mpack bundling & GitHub Release
```

- **Horizontal layout**: separate base packs and rule overlays live in `packs/<id>/`, with their conformance fixtures in `tests/<id>/`.
- **Vertical versioning**: `master` tracks the latest revision of each pack for clean line-by-line Git diffs; every historical version is preserved as an immutable Git tag (`<id>-v<version>`), a GitHub Release `.mpack` archive with `SHA256SUMS`, and a cumulative entry in `index.json`.
- **Data-only policy**: this repository distributes pure rule data, compatibility tables, and declarative YAML fixtures only—never client artwork, icons, 3D models, fonts, audio, or game binaries. Visual assets belong in local asset-only overlays (`kind: "overlay"`), which do not change rule `fingerprint` values.

## Usage with `mechcore`

1. Register this repository's static source index once:

```sh
mechcore pack source add mechpacks \
  https://raw.githubusercontent.com/qbisi/mechpacks/master/index.json
```

2. Browse available packs and install a version (verified automatically by both archive `sha256` and compiled `blake3` rule `fingerprint`):

```sh
mechcore pack list --available
mechcore pack add mechabellum@2.2.0.0.2409
```

3. Run `mechcore` using the installed logical pack name:

```sh
mechcore --pack mechabellum verify <fight-or-layout.yaml>
```

4. Optionally stack a local asset-only overlay (rule `fingerprint` stays identical):

```sh
mechcore pack add ./my-local-assets.mpack
mechcore --pack mechabellum --overlay my-local-assets rpc
```

## Conformance & Nightly CI

- **Local conformance check**:
  ```sh
  MECHCORE=/path/to/mechcore scripts/verify-conformance.sh
  ```
- **PR / push CI (`ci.yml`)**: validates all packs, fixtures, media hygiene, `index.json` fingerprint parity, and runs all 1,384 conformance fixtures against the pinned `qbisi/mechcore` commit in [`MECHCORE_REV`](MECHCORE_REV).
- **Mechcore Nightly CI (`nightly.yml`)**: runs daily at `20:00 UTC` (and on demand via `workflow_dispatch` or `repository_dispatch` `mechcore-conformance`) against floating `qbisi/mechcore@master` to catch upstream engine regressions early.

## Notice

See [`NOTICE`](NOTICE). This repository is an unofficial community data registry and distributes no copyrighted client media or binaries.
