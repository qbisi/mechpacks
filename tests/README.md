# Conformance Test Fixtures

Each subdirectory `tests/<pack_id>/` holds the pinned regression fight and
layout fixtures for the corresponding rule pack under `packs/<pack_id>/`.

## Layout (`tests/mechabellum/`)

| Bucket | Contents |
| --- | --- |
| `units/<unit>/` | Standard unit matchups (`m1-mirror` .. `m6-formations`) and historical unit duels |
| `mechanics/<domain>/` | Targeted mechanic regressions (`battle_skills`, `buffs`, `constructions`, `contraptions`, `control`, `damage`, `modifiers`, `movement`, `settlement`, `shields`, `summons`, `targeting`, `terrain`, `towers`, `weapons`) |
| `corpus/` | Anonymized pinned rounds extracted from match replays (`<id>-r<n>.yaml`) |

## Running Locally

```sh
MECHCORE=/path/to/mechcore scripts/verify-conformance.sh
# Or verify a single pack:
MECHCORE=/path/to/mechcore scripts/verify-conformance.sh mechabellum
```

- Only declarative `.yaml` fixtures are committed here; MCFR recordings and
  verification reports belong in local `work/` (gitignored).
- `packs/<pack_id>/` stays strictly free of test fixtures so `.mpack` release
  archives remain minimal and fast to download.
