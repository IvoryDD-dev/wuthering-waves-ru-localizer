#!/usr/bin/env python3
"""Apply a translation dictionary (en,ru CSV) to copies of the game's EN language databases.

For every table with Content+Id columns, rows whose stripped Content exists in the
dictionary get their Content replaced with the Russian translation. Row ids and
schema are left untouched; only Content values change.
"""
import argparse, csv, sqlite3, shutil
from pathlib import Path


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--dict-csv", required=True, help="CSV with en,ru columns")
    ap.add_argument("--src-dir", required=True, help="Directory with original lang_*.db files")
    ap.add_argument("--out-dir", required=True, help="Output directory for patched DBs")
    ap.add_argument("--only", default=None, help="Only patch this DB filename (smoke test)")
    args = ap.parse_args()

    src_dir = Path(args.src_dir)
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    csv.field_size_limit(10_000_000)
    trans = {}
    with open(args.dict_csv, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            en, ru = row.get("en", ""), row.get("ru", "")
            if en and ru:
                trans[en] = ru
    print(f"translations available: {len(trans):,}")

    changed_files = changed_rows = total_rows = 0
    for p in sorted(src_dir.glob("*.db")):
        if args.only and p.name != args.only:
            continue
        dest = out_dir / p.name
        shutil.copy2(p, dest)
        c = sqlite3.connect(dest)
        n = 0
        for (t,) in c.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall():
            cols = [x[1] for x in c.execute(f'PRAGMA table_info("{t}")')]
            if "Content" not in cols or "Id" not in cols:
                continue
            rows = c.execute(f'SELECT rowid, "Content" FROM "{t}"').fetchall()
            total_rows += len(rows)
            upd = []
            for rid, content in rows:
                if not isinstance(content, str) or not content.strip():
                    continue
                ru = trans.get(content.strip())
                if ru and ru != content:
                    upd.append((ru, rid))
                    n += 1
            if upd:
                c.executemany(f'UPDATE "{t}" SET "Content"=? WHERE rowid=?', upd)
        c.commit()
        c.close()
        if n:
            changed_files += 1
            changed_rows += n
            print(f"{p.name}: {n:,} rows changed")

    print(f"TOTAL: {changed_files} files, {changed_rows:,} rows changed out of {total_rows:,}")
    print(f"out: {out_dir}")


if __name__ == "__main__":
    main()
