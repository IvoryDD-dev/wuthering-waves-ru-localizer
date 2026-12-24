#!/usr/bin/env python3
"""LLM edit pass for leftover forbidden term variants after canonize.py.

Reads --todo JSONL ({"en","old","forbidden":[...]}), asks gpt-4.1-mini to replace the
forbidden variant(s) with the canonical glossary term in proper Russian grammar,
minimally editing the rest of the string. Token-masked, validated, batched.

Usage:
  python tools/canon_edit.py --todo todo.jsonl --out fixed.jsonl [--glossary ...]
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

sys.path.insert(0, os.path.dirname(__file__))
import context_translate as ct  # noqa: E402

SYS = """Ты — редактор русской локализации игры Wuthering Waves. Тебе дают строки (ru), в которых встречается запрещённый вариант термина (поле forbidden), и канонический термин из глоссария (поле canon).
Замени запрещённый вариант на канонический термин в правильной грамматической форме (падеж, число, род); при необходимости поправь согласование соседних слов. Остальной текст не пересказывай и не меняй без нужды.
Спецметки вида @@P0@@, @@P1@@ — это теги и плейсхолдеры: не меняй их, каждая должна остаться в ответе ровно один раз.
Верни строго JSON: {"rows":[{"id":"0","ru":"..."}]} для всех строк, id = номер строки."""


def canon_for(forb: str, glossary: list[dict]) -> str:
    low = forb.lower()
    for g in glossary:
        for f in g.get("forbidden", []):
            if f.lower() == low or f.lower() in low or low in f.lower():
                return g["ru"]
    return ""


def stem(word: str) -> str:
    w = word.lower()
    if w and w[-1] in "аяеиы":
        w = w[:-1]
    return w


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--todo", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--glossary", default=os.path.join(os.path.dirname(__file__), "..", "docs", "lockit", "glossary.tsv"))
    ap.add_argument("--endpoint", default=None)
    ap.add_argument("--model", default=ct.DEFAULT_MODEL)
    ap.add_argument("--api-key-env", default="AZURE_OPENAI_API_KEY")
    ap.add_argument("--batch", type=int, default=15)
    args = ap.parse_args()

    endpoint = ct.resolve_endpoint(args.endpoint)
    api_key = ct.load_api_key(args.api_key_env)
    glossary = ct.load_glossary(args.glossary)

    todo = [json.loads(l) for l in open(args.todo, encoding="utf-8") if l.strip()]
    print("todo rows:", len(todo))

    done = set()
    if os.path.isfile(args.out):
        for l in open(args.out, encoding="utf-8"):
            try:
                done.add(json.loads(l)["en"])
            except Exception:
                pass

    pending = [t for t in todo if t["en"] not in done]
    out_f = open(args.out, "a", encoding="utf-8", newline="\n")

    def run_batch(batch):
        items = []
        masks = []
        canons = []
        for i, t in enumerate(batch):
            forb = (t.get("forbidden") or [""])[0]
            canon = canon_for(forb, glossary)
            canons.append((forb, canon))
            m, toks = ct.mask_text(t["old"], "")
            masks.append((m, toks))
            items.append({"id": str(i), "ru": m, "forbidden": forb, "canon": canon})
        user = json.dumps({"items": items}, ensure_ascii=False)
        parsed, usage = ct.call_llm(SYS, user, api_key, endpoint, args.model, temperature=0.0, max_tokens=4000)
        got = {str(x.get("id")): str(x.get("ru", "")) for x in (parsed.get("rows") or [])}
        return got, masks, canons, usage

    total_usage = 0
    ok = bad = 0
    idx = 0
    while idx < len(pending):
        batch = pending[idx:idx + args.batch]
        idx += len(batch)
        try:
            got, masks, canons, usage = run_batch(batch)
            total_usage += usage
        except Exception as e:
            print("batch error:", repr(e))
            continue
        for i, t in enumerate(batch):
            raw = got.get(str(i), "")
            m, toks = masks[i]
            new, tok_ok = ct.unmask(raw, toks)
            forb, canon = canons[i]
            okc = tok_ok and new.strip() and forb.lower() not in new.lower()
            if okc and canon:
                if stem(canon.split()[-1]) not in new.lower():
                    okc = False
            if okc:
                ok += 1
                out_f.write(json.dumps({"en": t["en"], "ru": new}, ensure_ascii=False) + "\n")
            else:
                bad += 1
                out_f.write(json.dumps({"en": t["en"], "ru": None, "old": t["old"],
                                        "error": "invalid", "got": raw[:200]}, ensure_ascii=False) + "\n")
        out_f.flush()
        print(f"progress {min(idx, len(pending))}/{len(pending)} ok={ok} bad={bad} usage={total_usage}", flush=True)
    out_f.close()
    print("DONE ok=%d bad=%d usage=%d" % (ok, bad, total_usage))


if __name__ == "__main__":
    main()
