#!/usr/bin/env python3
r"""Extract the game's EN language databases (lang_*.db) from the current paks.

Needs the `wuwa_pak` helper package (pip install from its repo / wheel).
Nothing here embeds a game version: point --paks-dir at the game and it reads
whatever paks are installed right now (after an update the new DBs come out).

Example:
    python tools/extract_lang_db.py --paks-dir "C:\Program Files\Wuthering Waves\Wuthering Waves Game\Client\Content\Paks" --out lang_db
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from common import DEFAULT_PAK_KEY, detect_game_version, find_game_paks_dir


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--paks-dir", default=None, help="Game Client/Content/Paks (auto-detected if omitted)")
    ap.add_argument("--out", required=True, help="Output directory for extracted *.db")
    ap.add_argument("--lang", default="en", help="Language folder under ConfigDB (default: en)")
    ap.add_argument("--key", default=os.environ.get("WUWA_PAK_KEY", DEFAULT_PAK_KEY), help="Pak AES key (hex)")
    ap.add_argument("--include-mod-paks", action="store_true", help="Also read *_P.pak overlay paks")
    args = ap.parse_args()

    try:
        from wuwa_pak.pak import PakArchive
    except Exception as e:  # pragma: no cover
        raise SystemExit(f"wuwa_pak is required (pip install ...): {e}")

    paks_dir = find_game_paks_dir(args.paks_dir)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    print("game version:", detect_game_version(paks_dir))

    entries: dict[str, tuple[Path, object]] = {}
    for pak in sorted(paks_dir.glob("*.pak")):
        if not args.include_mod_paks and pak.name.lower().endswith("_p.pak"):
            continue
        try:
            arch = PakArchive.open(str(pak), args.key)
        except Exception:
            continue
        for e in arch.entries:
            n = e.name.replace("\\", "/")
            low = n.lower()
            if "/configdb/" in low and f"/{args.lang.lower()}/" in low and low.endswith(".db"):
                entries[Path(n).name] = (pak, e)

    print(f"found {args.lang} db entries: {len(entries)}")

    by_pak: dict[Path, list[tuple[str, object]]] = {}
    for name, (pak, e) in entries.items():
        by_pak.setdefault(pak, []).append((name, e))

    total = 0
    for pak, items in by_pak.items():
        arch = PakArchive.open(str(pak), args.key)
        for name, e in items:
            (out / name).write_bytes(arch.extract_entry(e))
            total += 1
    print(f"extracted: {total} -> {out}")


if __name__ == "__main__":
    main()
