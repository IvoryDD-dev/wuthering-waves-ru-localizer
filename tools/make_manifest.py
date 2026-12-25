#!/usr/bin/env python3
"""Add/update a release entry in manifest.json (assets are GitHub Release assets).

The installer reads manifest.json and downloads the pak for the installed game
version; nothing is hard-coded in the installer/scripts any more.

Example (after the new pak is built and uploaded to a GitHub release):
    python tools/make_manifest.py --version 4.0.0 --tag v2.0.0 ^
        --pak build\\WuWa_RU_4.0.0_P.pak --dictionary build\\wuwa_ru_dictionary.csv --strings 231411
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from common import REPO, sha256_file


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--version", required=True, help="Game version this release targets, e.g. 4.0.0")
    ap.add_argument("--tag", required=True, help="GitHub release tag, e.g. v2.0.0")
    ap.add_argument("--pak", required=True, help="Path to the built .pak")
    ap.add_argument("--dictionary", required=True, help="Path to the dictionary CSV")
    ap.add_argument("--strings", type=int, default=None, help="Number of translated strings (optional)")
    ap.add_argument("--loader-winmm", default=None, help="Path to built loader winmm.dll proxy (optional)")
    ap.add_argument("--loader-sig", default=None, help="Path to built loader wuwa_ru_sig.dll payload (optional)")
    ap.add_argument("--manifest", default=str(Path(__file__).resolve().parent.parent / "manifest.json"))
    ap.add_argument("--release-url", default=None, help="Override release download base URL")
    ap.add_argument("--no-latest", action="store_true", help="Do not switch manifest['latest']")
    args = ap.parse_args()

    pak = Path(args.pak)
    dic = Path(args.dictionary)
    manifest_path = Path(args.manifest)

    manifest = json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.is_file() else {"schema": 1}
    manifest["schema"] = manifest.get("schema", 1)
    manifest["repo"] = REPO
    versions = manifest.setdefault("versions", {})

    release_url = args.release_url or f"https://github.com/{REPO}/releases/download/{args.tag}"
    entry = {
        "release_tag": args.tag,
        "release_url": release_url.rstrip("/"),
        "pak": pak.name,
        "pak_sha256": sha256_file(pak),
        "pak_bytes": pak.stat().st_size,
        "dictionary": dic.name,
        "dictionary_sha256": sha256_file(dic),
        "dictionary_bytes": dic.stat().st_size,
    }
    if args.strings is not None:
        entry["strings"] = args.strings

    old_entry = versions.get(args.version) or {}
    if args.loader_winmm or args.loader_sig:
        if not (args.loader_winmm and args.loader_sig):
            raise SystemExit("pass both --loader-winmm and --loader-sig")
        winmm = Path(args.loader_winmm)
        sig = Path(args.loader_sig)
        entry["loader"] = {
            "winmm": {"asset": "winmm.dll", "sha256": sha256_file(winmm), "bytes": winmm.stat().st_size},
            "sig": {"asset": "wuwa_ru_sig.dll", "sha256": sha256_file(sig), "bytes": sig.stat().st_size},
        }
    elif "loader" in old_entry:
        entry["loader"] = old_entry["loader"]

    versions[args.version] = entry
    if not args.no_latest:
        def vkey(v: str) -> tuple:
            try:
                return tuple(int(x) for x in v.split("."))
            except ValueError:
                return (0,)
        manifest["latest"] = max(versions, key=vkey)

    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"manifest updated: {manifest_path}")
    print(json.dumps({"latest": manifest['latest'], args.version: entry}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
