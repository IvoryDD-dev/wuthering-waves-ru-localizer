#!/usr/bin/env python3
"""Find game DB strings missing from the RU dictionary and build context_translate rows.

Scans every table with Id+Content columns in the given DB directory, collects unique
stripped English strings that have no translation in --dict-csv, skips non-Latin
rows (decorative separators, CJK/Korean lyrics; they need separate handling), sorts
them in natural Id order (scene lines of MultiText stay consecutive) and writes a
JSONL file with {id, group, order, en, old=""} ready for tools/context_translate.py.

Usage:
  python tools/build_new_rows.py --db-dir wuwa_extract/lang_db_400 \
      --dict-csv azure_final_ru_canon2.csv --out new_rows.jsonl
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import sqlite3
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

LATIN_RE = re.compile(r"[A-Za-z]{2,}")
_SPLIT_RE = re.compile(r"(\d+)")


def _nat(s: str) -> list[tuple[int, int | str]]:
    return [(0, int(t)) if t.isdigit() else (1, t.lower()) for t in _SPLIT_RE.split(str(s)) if t]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db-dir", required=True, help="Directory with lang_*.db (EN SQLite DBs)")
    ap.add_argument("--dict-csv", required=True, help="Existing translation dictionary (en,ru)")
    ap.add_argument("--out", required=True, help="Output JSONL for context_translate.py")
    ap.add_argument("--group", default="new", help="group value for all rows (default: new)")
    ap.add_argument("--include-non-latin", action="store_true",
                    help="also include rows without 2+ Latin letters")
    args = ap.parse_args()

    csv.field_size_limit(10_000_000)
    known: set[str] = set()
    with open(args.dict_csv, encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            en, ru = (r.get("en") or "").strip(), r.get("ru") or ""
            if en and ru:
                known.add(en)
    print(f"dictionary keys: {len(known):,}")

    seen: set[str] = set()
    entries: list[dict] = []
    skipped_non_latin = 0
    db_dir = Path(args.db_dir)
    for p in sorted(db_dir.glob("*.db")):
        stem = p.stem
        c = sqlite3.connect(p)
        try:
            tables = [r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")]
            for t in tables:
                cols = [x[1] for x in c.execute(f'PRAGMA table_info("{t}")')]
                if "Content" not in cols or "Id" not in cols:
                    continue
                for rid, content in c.execute(f'SELECT "Id", "Content" FROM "{t}"'):
                    if not isinstance(content, str):
                        continue
                    en = content.strip()
                    if not en or en in known or en in seen:
                        continue
                    if not args.include_non_latin and not LATIN_RE.search(en):
                        skipped_non_latin += 1
                        continue
                    seen.add(en)
                    entries.append({
                        "id": f"{stem}:{t}:{rid}",
                        "group": args.group,
                        "en": en,
                        "_db": stem, "_table": t, "_rid": str(rid),
                    })
        finally:
            c.close()

    entries.sort(key=lambda e: (_nat(e["_db"]), _nat(e["_table"]), _nat(e["_rid"]), e["en"].lower()))
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        for i, e in enumerate(entries):
            f.write(json.dumps({
                "id": e["id"], "group": e["group"], "order": i,
                "en": e["en"], "old": "",
            }, ensure_ascii=False) + "\n")
    print(f"rows: {len(entries):,}  skipped non-latin: {skipped_non_latin:,}  -> {out}")
    if entries:
        print("first:", entries[0]["id"], "|", entries[0]["en"][:80].replace("\n", " / "))
        print("last :", entries[-1]["id"], "|", entries[-1]["en"][:80].replace("\n", " / "))


if __name__ == "__main__":
    main()
