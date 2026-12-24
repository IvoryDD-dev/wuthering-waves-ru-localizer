#!/usr/bin/env python3
"""Mechanical canonisation of the WuWa RU dictionary (LocKit glossary canons).

Applies safe, inflected replacements of forbidden variants (see docs/lockit/glossary.tsv
column `forbidden`) to the canonical forms. Grammar-dependent leftovers (Fast Travel
verb phrases, adjectival Fusion etc.) are reported to --todo for a follow-up LLM edit pass.

Usage:
  python tools/canonize.py --dict in.csv --out out.csv --journal journal.tsv --todo todo.jsonl
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import re
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

# inflected forms: forbidden literal (case-insensitive) -> canonical literal
PAIRS = [
    # Jinzhou
    ("Дзиньчжоу", "Цзиньчжоу"), ("Цзинчжоу", "Цзиньчжоу"), ("Дзинчжоу", "Цзиньчжоу"),
    # Lahai-Roi
    ("Лахай-Рои", "Лахай-Рой"), ("Лахай Рой", "Лахай-Рой"),
    # Rinascita / Mengzhou
    ("Ринашчита", "Ринашита"), ("Менчжоу", "Мэнчжоу"),
    # Havoc element -> Хаос
    ("Хавока", "Хаоса"), ("Хавоку", "Хаосу"), ("Хавоком", "Хаосом"), ("Хавоке", "Хаосе"),
    ("Хавок", "Хаос"), ("хавок", "хаос"),
    # Sentinel -> Страж
    ("Сентинела", "Стража"), ("Сентинелу", "Стражу"), ("Сентинелом", "Стражом"),
    ("Сентинеле", "Страже"), ("Сентинелы", "Стражи"), ("Сентинелов", "Стражей"),
    ("Сентинел", "Страж"),
    # Resonance Nexus
    ("Резонансный Узел", "Резонансный Нексус"), ("Резонансный узел", "Резонансный Нексус"),
    ("узла резонанса", "Резонансного Нексуса"), ("Узла резонанса", "Резонансного Нексуса"),
    ("Узел резонанса", "Резонансный Нексус"),
    # Resonance Beacon: Маяк резонанса -> Резонансный маяк (inflected)
    ("маяк резонанса", "Резонансный маяк"), ("Маяк резонанса", "Резонансный маяк"),
    ("маяка резонанса", "Резонансного маяка"), ("Маяка резонанса", "Резонансного маяка"),
    ("маяку резонанса", "Резонансному маяку"), ("Маяку резонанса", "Резонансному маяку"),
    ("маяком резонанса", "Резонансным маяком"), ("Маяком резонанса", "Резонансным маяком"),
    ("маяки резонанса", "Резонансные маяки"), ("Маяки резонанса", "Резонансные маяки"),
    ("маяков резонанса", "Резонансных маяков"), ("Маяков резонанса", "Резонансных маяков"),
    ("маякам резонанса", "Резонансным маякам"), ("маяками резонанса", "Резонансными маяками"),
    ("маяках резонанса", "Резонансных маяках"),
    # Autopuppet: autopuppeteer/autopuppet variants -> автокукл
    ("Автокукловоды", "Автокуклы"), ("автокукловоды", "автокуклы"),
    ("Автокукловодов", "Автокуклов"), ("автокукловодов", "автокуклов"),
    ("Автокукловодам", "Автокуклам"), ("Автокукловодами", "Автокуклами"),
    ("Автокукловодах", "Автокуклах"), ("Автокукловода", "Автокукла"),
    ("Автокукловоду", "Автокуклу"), ("Автокукловодом", "Автокуклом"),
    ("Автокукловоде", "Автокукле"), ("Автокукловод", "Автокукл"),
    ("автокукловод", "автокукл"),
    # автокукольник(и)
    ("Автокукольники", "Автокуклы"), ("автокукольники", "автокуклы"),
    ("Автокукольников", "Автокуклов"), ("автокукольников", "автокуклов"),
    ("Автокукольникам", "Автокуклам"), ("Автокукольниками", "Автокуклами"),
    ("Автокукольниках", "Автокуклах"), ("Автокукольника", "Автокукла"),
    ("Автокукольнику", "Автокуклу"), ("Автокукольником", "Автокуклом"),
    ("Автокукольнике", "Автокукле"), ("Автокукольник", "Автокукл"),
    ("автокукольник", "автокукл"),
    # автокуклун
    ("Автокуклуна", "Автокукла"), ("Автокуклуну", "Автокуклу"), ("Автокуклуном", "Автокуклом"),
    ("Автокуклуне", "Автокукле"), ("Автокуклуны", "Автокуклы"), ("Автокуклунов", "Автокуклов"),
    ("Автокуклунам", "Автокуклам"), ("Автокуклунами", "Автокуклами"),
    ("Автокуклунах", "Автокуклах"), ("Автокуклун", "Автокукл"),
    # Fast Travel: nominal variants
    ("Быстрая поездка", "Быстрое перемещение"), ("быстрая поездка", "быстрое перемещение"),
    ("Быструю поездку", "Быстрое перемещение"), ("Быстрой поездки", "Быстрого перемещения"),
    ("Быстрой поездке", "Быстрому перемещению"), ("Быстрой поездкой", "Быстрым перемещением"),
    ("Быстрая телепортация", "Быстрое перемещение"), ("быстрая телепортация", "быстрое перемещение"),
    ("Быструю телепортацию", "Быстрое перемещение"), ("Быстрой телепортации", "Быстрого перемещения"),
    ("Быстрой телепортацией", "Быстрым перемещением"), ("Быстрые телепортации", "Быстрые перемещения"),
    ("Быстрый переход", "Быстрое перемещение"), ("быстрый переход", "быстрое перемещение"),
    ("Быстрого перехода", "Быстрого перемещения"), ("Быстрому переходу", "Быстрому перемещению"),
    ("Быстрым переходом", "Быстрым перемещением"), ("Быстрые переходы", "Быстрые перемещения"),
]

# regex rules (function based)
def _repl_black_shores(m: re.Match) -> str:
    return f"{m.group(1)}ёрн{m.group(2)} {m.group(3).lower()}ерег{m.group(4)}"

REGEX_RULES = [
    # Чёрные берега: force ё and lowercase "берега..."
    (re.compile(r"([Чч])ерн(\w*)\s+([Бб])ерег(\w*)"), _repl_black_shores),
    # standalone Спектро -> Спектра (keep case)
    (re.compile(r"\bСпектро\b"), lambda m: "Спектра"),
    (re.compile(r"\bспектро\b"), lambda m: "спектра"),
]

# forbidden strings from glossary for the leftover report (word-ish, case-insensitive)
FORBIDDEN = []


def load_forbidden(glossary_path: str) -> list[str]:
    out = []
    with open(glossary_path, encoding="utf-8") as f:
        lines = f.read().splitlines()
    header = lines[0].split("\t")
    for line in lines[1:]:
        if not line.strip():
            continue
        p = line.split("\t")
        row = dict(zip(header, p + [""] * (4 - len(p))))
        for fb in row.get("forbidden", "").split(";"):
            fb = fb.strip()
            if fb:
                out.append(fb)
    return sorted(set(out), key=len, reverse=True)


def adapt_case(src: str, dst: str) -> str:
    if src.isupper() and len(src) > 1:
        return dst.upper()
    if src[:1].isupper() and dst[:1].islower():
        return dst[0].upper() + dst[1:]
    if src[:1].islower() and dst[:1].isupper():
        return dst[0].lower() + dst[1:]
    return dst


def apply_pairs(text: str, pairs: list[tuple[str, str]]) -> tuple[str, int]:
    n = 0
    for src, dst in pairs:
        pat = re.compile(re.escape(src), re.IGNORECASE)

        def repl(m: re.Match, _src=src, _dst=dst) -> str:
            return adapt_case(m.group(0), _dst)

        text, k = pat.subn(repl, text)
        n += k
    return text, n


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dict", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--journal", default=None)
    ap.add_argument("--todo", default=None, help="JSONL of rows with leftover forbidden variants")
    ap.add_argument("--glossary", default=str(__import__("pathlib").Path(__file__).resolve().parent.parent / "docs" / "lockit" / "glossary.tsv"))
    args = ap.parse_args()

    forb = load_forbidden(args.glossary)
    left_rx = []
    for fb in forb:
        # word-ish: not inside a longer cyrillic word on the left; right side may be an ending
        left_rx.append((fb, re.compile(r"(?<![А-Яа-яЁё])" + re.escape(fb), re.IGNORECASE)))

    rows = list(csv.DictReader(open(args.dict, encoding="utf-8-sig", newline="")))
    changed = 0
    total_repl = 0
    todo = []
    with open(args.out, "w", encoding="utf-8", newline="") as fo, \
         (open(args.journal, "w", encoding="utf-8", newline="\n") if args.journal else open(os.devnull, "w")) as fj:
        w = csv.writer(fo)
        w.writerow(["en", "ru"])
        if args.journal:
            fj.write("en\told_ru\tnew_ru\n")
        for r in rows:
            en, ru = r.get("en", ""), r.get("ru", "")
            new = ru
            n = 0
            new, k = apply_pairs(new, PAIRS)
            n += k
            for rx, fn in REGEX_RULES:
                new, k2 = rx.subn(fn, new)
                n += k2
            if n:
                changed += 1
                total_repl += n
                if args.journal:
                    fj.write((en.replace("\t", " ") + "\t" + ru.replace("\n", "\\n").replace("\t", " ") + "\t" + new.replace("\n", "\\n").replace("\t", " ")).replace("\r", "") + "\n")
            w.writerow([en, new])
            # leftover check
            hits = []
            for fb, rx in left_rx:
                m = rx.search(new)
                if m:
                    hits.append(fb)
            if hits and args.todo:
                todo.append({"en": en, "old": new, "forbidden": hits})

    print(f"rows={len(rows)} changed={changed} replacements={total_repl} todo={len(todo)}")
    if args.todo:
        with open(args.todo, "w", encoding="utf-8", newline="\n") as ft:
            for x in todo:
                ft.write(json.dumps(x, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
