#!/usr/bin/env python3
"""Validate mechpacks contents and maintain static index.json."""

from __future__ import annotations

import argparse
import datetime as dt
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
PACKS_DIR = ROOT / "packs"
TESTS_DIR = ROOT / "tests"
INDEX_PATH = ROOT / "index.json"

REQUIRED_SHARDS = (
    "meta.json",
    "units.json",
    "technologies.json",
    "maps.json",
    "commander_skills.json",
    "equipments.json",
    "officers.json",
    "reinforcements.json",
)
FORBIDDEN_MEDIA_EXTS = {
    ".png",
    ".jpg",
    ".jpeg",
    ".webp",
    ".gif",
    ".bmp",
    ".tga",
    ".dds",
    ".glb",
    ".gltf",
    ".fbx",
    ".obj",
    ".ttf",
    ".otf",
    ".woff",
    ".woff2",
    ".ogg",
    ".wav",
    ".mp3",
    ".mp4",
    ".dll",
    ".so",
    ".dylib",
    ".exe",
}
ID_RE = re.compile(r"^[a-z0-9][a-z0-9_-]*$")
HEX64_RE = re.compile(r"^[0-9a-f]{64}$")


def version_key(version: str) -> tuple[tuple[int, int | str], ...]:
    parts: list[tuple[int, int | str]] = []
    for seg in version.split("."):
        if seg.isdigit():
            parts.append((0, int(seg)))
        else:
            parts.append((1, seg))
    return tuple(parts)


def validate_packs() -> list[str]:
    errors: list[str] = []
    if not PACKS_DIR.is_dir():
        return [f"missing packs directory: {PACKS_DIR}"]

    pack_dirs = sorted(p for p in PACKS_DIR.iterdir() if p.is_dir())
    if not pack_dirs:
        return ["packs/ contains no pack directories"]

    for pack_dir in pack_dirs:
        manifest_path = pack_dir / "pack.json"
        if not manifest_path.is_file():
            errors.append(f"{pack_dir.relative_to(ROOT)}: missing pack.json")
            continue
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        except Exception as exc:
            errors.append(f"{manifest_path.relative_to(ROOT)}: invalid JSON: {exc}")
            continue

        if manifest.get("schema_version") != 1:
            errors.append(f"{manifest_path.relative_to(ROOT)}: schema_version must be 1")
        pack_id = manifest.get("id", "")
        if not isinstance(pack_id, str) or not ID_RE.match(pack_id):
            errors.append(f"{manifest_path.relative_to(ROOT)}: invalid pack id {pack_id!r}")
        elif pack_id != pack_dir.name:
            errors.append(
                f"{manifest_path.relative_to(ROOT)}: id {pack_id!r} does not match directory {pack_dir.name!r}"
            )

        if manifest.get("assets_manifest") is not None:
            errors.append(
                f"{manifest_path.relative_to(ROOT)}: data-only registry packs must not declare assets_manifest"
            )

        kind = manifest.get("kind", "pack")
        if kind == "pack":
            data_dir = pack_dir / manifest.get("data_dir", "data")
            for shard in REQUIRED_SHARDS:
                shard_path = data_dir / shard
                if not shard_path.is_file():
                    errors.append(f"{pack_dir.relative_to(ROOT)}: missing shard {shard}")
                else:
                    try:
                        obj = json.loads(shard_path.read_text(encoding="utf-8"))
                        if not isinstance(obj, dict):
                            errors.append(f"{shard_path.relative_to(ROOT)}: expected JSON object")
                    except Exception as exc:
                        errors.append(f"{shard_path.relative_to(ROOT)}: invalid JSON: {exc}")

        for path in pack_dir.rglob("*"):
            if path.is_symlink():
                errors.append(f"{path.relative_to(ROOT)}: symlinks are forbidden")
            elif path.is_file():
                if path.suffix.lower() in FORBIDDEN_MEDIA_EXTS:
                    errors.append(
                        f"{path.relative_to(ROOT)}: forbidden binary/media asset in data-only registry"
                    )
                elif path.suffix.lower() == ".json":
                    try:
                        json.loads(path.read_text(encoding="utf-8"))
                    except Exception as exc:
                        errors.append(f"{path.relative_to(ROOT)}: invalid JSON: {exc}")
    return errors


def validate_tests() -> list[str]:
    errors: list[str] = []
    if not TESTS_DIR.is_dir():
        return errors
    for child in sorted(TESTS_DIR.iterdir()):
        if not child.is_dir():
            continue
        pack_dir = PACKS_DIR / child.name
        if not (pack_dir / "pack.json").is_file():
            errors.append(
                f"{child.relative_to(ROOT)}: no matching packs/{child.name}/pack.json"
            )
        for path in child.rglob("*"):
            if path.is_symlink():
                errors.append(f"{path.relative_to(ROOT)}: symlinks are forbidden")
            elif path.is_file() and path.suffix.lower() in FORBIDDEN_MEDIA_EXTS:
                errors.append(
                    f"{path.relative_to(ROOT)}: forbidden binary/media file under tests/"
                )
    return errors


def validate_index() -> list[str]:
    errors: list[str] = []
    if not INDEX_PATH.is_file():
        return [f"missing {INDEX_PATH.relative_to(ROOT)}"]
    try:
        index = json.loads(INDEX_PATH.read_text(encoding="utf-8"))
    except Exception as exc:
        return [f"index.json: invalid JSON: {exc}"]

    if index.get("schema_version") != 1:
        errors.append("index.json: schema_version must be 1")
    packs = index.get("packs")
    if not isinstance(packs, list):
        return errors + ["index.json: `packs` must be a list"]

    seen: set[tuple[str, str, str]] = set()
    for i, entry in enumerate(packs):
        if not isinstance(entry, dict):
            errors.append(f"index.json: packs[{i}] must be an object")
            continue
        pack_id = entry.get("id", "")
        version = entry.get("version", "")
        kind = entry.get("kind", "pack")
        url = entry.get("url", "")
        sha256 = entry.get("sha256", "")
        fingerprint = entry.get("fingerprint")

        if not isinstance(pack_id, str) or not ID_RE.match(pack_id):
            errors.append(f"index.json: packs[{i}] invalid id {pack_id!r}")
        if not isinstance(version, str) or not version.strip():
            errors.append(f"index.json: packs[{i}] empty version")
        if kind not in ("pack", "overlay"):
            errors.append(f"index.json: packs[{i}] invalid kind {kind!r}")
        if not isinstance(url, str) or not url.startswith("https://"):
            errors.append(f"index.json: packs[{i}] url must start with https://")
        if not isinstance(sha256, str) or not HEX64_RE.match(sha256):
            errors.append(f"index.json: packs[{i}] sha256 must be 64 lowercase hex chars")
        if fingerprint is not None and (
            not isinstance(fingerprint, str) or not HEX64_RE.match(fingerprint)
        ):
            errors.append(f"index.json: packs[{i}] fingerprint must be 64 lowercase hex chars")
        key = (kind, str(pack_id), str(version))
        if key in seen:
            errors.append(f"index.json: duplicate entry {key}")
        seen.add(key)

    return errors


def upsert_bundle_report(report_path: pathlib.Path, url: str) -> None:
    report = json.loads(report_path.read_text(encoding="utf-8"))
    if INDEX_PATH.is_file():
        index = json.loads(INDEX_PATH.read_text(encoding="utf-8"))
    else:
        index = {"schema_version": 1, "packs": []}

    entry: dict[str, object] = {
        "id": report["id"],
        "version": report["version"],
        "compat_build": report["compat_build"],
        "kind": report.get("kind", "pack"),
        "capabilities": report.get("capabilities", ["builtin_v1"]),
        "url": url,
        "sha256": report["sha256"],
        "size_bytes": report["size_bytes"],
    }
    if report.get("extends") is not None:
        entry["extends"] = report["extends"]
    if report.get("fingerprint") is not None:
        entry["fingerprint"] = report["fingerprint"]

    packs = [
        item
        for item in index.get("packs", [])
        if not (
            item.get("id") == entry["id"]
            and item.get("version") == entry["version"]
            and item.get("kind", "pack") == entry["kind"]
        )
    ]
    packs.append(entry)
    packs.sort(
        key=lambda item: (
            str(item.get("id", "")),
            str(item.get("kind", "pack")),
            version_key(str(item.get("version", ""))),
        )
    )

    index["schema_version"] = 1
    index["generated_at"] = (
        dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    )
    index["packs"] = packs
    INDEX_PATH.write_text(json.dumps(index, indent=2) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("check", help="Validate all packs/ and index.json")
    upsert = sub.add_parser(
        "upsert", help="Upsert a `mechcore pack bundle` JSON report into index.json"
    )
    upsert.add_argument("--report", required=True, type=pathlib.Path)
    upsert.add_argument("--url", required=True)

    args = parser.parse_args()
    if args.cmd == "upsert":
        upsert_bundle_report(args.report, args.url)

    errors = validate_packs() + validate_tests() + validate_index()
    if errors:
        for err in errors:
            print(f"error: {err}", file=sys.stderr)
        return 1
    print("mechpacks check passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
