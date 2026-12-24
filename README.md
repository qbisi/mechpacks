# mechpacks

Standalone `ModPack` rule-pack registry and `.mpack` distribution repository for [`mechcore`](https://github.com/qbisi/mechcore).

## Repository Layout

```text
mechpacks/
├── index.json                  # Static pack source index (schema_version: 1)
├── packs/
│   └── <pack_id>/              # Latest version of each pack or rule overlay
│       ├── pack.json           # ModPack manifest
│       ├── data/*.json         # Pure numerical rule shards (no client media)
│       └── compat/*.json       # Optional cross-version aliases & retired cards
├── scripts/
│   └── build-index.py          # Validate packs/index.json and upsert releases
└── .github/workflows/
    ├── ci.yml                  # Schema, JSON, index, and media-hygiene checks
    └── release.yml             # Deterministic .mpack bundling & GitHub Release
```

- **Horizontal layout**: separate base packs and rule overlays live in `packs/<id>/`.
- **Vertical versioning**: `main` tracks the latest revision of each pack for clean line-by-line Git diffs; every historical version is preserved as an immutable Git tag (`<id>-v<version>`), a GitHub Release `.mpack` archive with `SHA256SUMS`, and a cumulative entry in `index.json`.
- **Data-only policy**: this repository distributes pure rule data and compatibility tables only—never client artwork, icons, 3D models, fonts, audio, or game binaries. Visual assets belong in local asset-only overlays (`kind: "overlay"`), which do not change rule `fingerprint` values.

## Usage with `mechcore`

1. Register this repository's static source index once:

```sh
mechcore pack source add mechpacks \
  https://raw.githubusercontent.com/qbisi/mechpacks/main/index.json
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

## Notice

See [`NOTICE`](NOTICE). This repository is an unofficial community data registry and distributes no copyrighted client media or binaries.
