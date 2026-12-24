#!/usr/bin/env python3
"""Context-aware WuWa translator (LocKit pipeline).

Masks tags/placeholders ({...}, <color>, %s, \\n ...) as @@P0@@, @@P1@@ ... before sending,
translates scenes (groups of consecutive lines, <= ~25 per request) with the glossary and
styleguide, unmasks, validates (tokens restored exactly once, length, glossary-forbidden
variants), retries invalid lines individually.

Input JSONL rows: {"id": "...", "en": "...", "old": "...", "group": "...", "order": 1}
Output JSONL:     {"id": "...", "group": "...", "en": "...", "old": "...", "new": "...",
                   "ok": true/false, "error": "...", "attempts": 1, "usage": 1234}

Usage:
  python tools/context_translate.py --rows pilot_rows.jsonl --out pilot_results.jsonl
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request

try:  # console codepage on Windows is cp1251/cp866; keep stdout UTF-8
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

DEFAULT_ENDPOINT = "https://llll1.openai.azure.com/openai/v1/chat/completions"
DEFAULT_MODEL = "gpt-4.1-mini"


def resolve_endpoint(explicit: str | None = None) -> str:
    """AZURE_OPENAI_ENDPOINT is the resource base URL (https://xxx.openai.azure.com);
    turn it into the /openai/v1/chat/completions endpoint when needed."""
    ep = (explicit or os.environ.get("AZURE_OPENAI_ENDPOINT") or DEFAULT_ENDPOINT).strip()
    if "/chat/completions" not in ep:
        ep = ep.rstrip("/") + "/openai/v1/chat/completions"
    return ep

TOKEN_RE = re.compile(
    r"</?[A-Za-z][A-Za-z0-9]*(?:=[^<>]*|\s+[^<>]*)?\s*/?>"
    r"|\{[^{}]*\}"
    r"|%[0-9]*\$?[sdif%]"
    r"|\\n|\n|\t"
    r"|&(?:quot|amp|lt|gt|#\d+);"
)
MARK_RE = re.compile(r"@@P(\d+)@@")
GENDER_RE = re.compile(r"^\{Male=[^{}]+;Female=[^{}]+\}$")

SYS_TEMPLATE = """Ты — профессиональный локализатор русской версии Wuthering Waves (WuWa). Ты переводишь сцену: несколько последовательных реплик/строк игры с английского на русский. Пиши так, как пишут в хорошей русской локализации: естественно, живо и точно, без канцелярита и кальк. Учитывай контекст сцены: кто с кем говорит, тон, краткость (короткая реплика — короткая), род и число. Сохраняй смысл, числа, отрицания, условия и факты оригинала; ничего не добавляй от себя.

Спецметки вида @@P0@@, @@P1@@ — это теги, плейсхолдеры, переносы строк и служебные токены. НЕ переводи, не меняй и не удаляй их: каждая метка должна встретиться в твоём ответе ровно один раз, на подходящем по смыслу месте.

__GLOSSARY__

__STYLEGUIDE__

__CHARACTERS__

Верни строго JSON-объект: {"rows":[{"id":"0","ru":"..."}]} для всех строк сцены, id = номер строки ([0], [1], ...). Никакого текста вне JSON."""


def load_api_key(env_name: str = "AZURE_OPENAI_API_KEY") -> str:
    """Key from env (env_name) or from ~/.config/opencode/opencode.jsonc providers."""
    if env_name:
        key = os.environ.get(env_name)
        if key:
            return key
    cfg = os.path.join(os.path.expanduser("~"), ".config", "opencode", "opencode.jsonc")
    try:
        data = json.load(open(cfg, encoding="utf-8"))
        for prov in ("azure-openai", "azure-foundry"):
            v = data.get("providers", {}).get(prov, {})
            k = (v.get("settings") or {}).get("apiKey") or (v.get("headers") or {}).get("api-key")
            if k:
                return k
    except Exception:
        pass
    return ""


def load_glossary(path: str) -> list[dict]:
    out = []
    if not path or not os.path.isfile(path):
        return out
    with open(path, encoding="utf-8") as f:
        lines = f.read().splitlines()
    if not lines:
        return out
    header = lines[0].split("\t")
    for line in lines[1:]:
        if not line.strip():
            continue
        p = line.split("\t")
        if len(p) < 3:
            p = p + [""] * (3 - len(p))
        row = dict(zip(header, p))
        out.append({
            "en": row.get("en", ""),
            "kind": row.get("kind", "term"),
            "ru": row.get("ru", ""),
            "forbidden": [x.strip() for x in row.get("forbidden", "").split(";") if x.strip()],
        })
    return out


def read_text(path: str | None, limit: int = 4000) -> str:
    if not path or not os.path.isfile(path):
        return ""
    return open(path, encoding="utf-8").read()[:limit]


def mask_text(text: str, old_ru: str = "") -> tuple[str, list[str]]:
    """Replace tokens by @@P<i>@@ markers; gender braces restore from old_ru when possible."""
    old_genders = [m.group(0) for m in TOKEN_RE.finditer(old_ru or "") if GENDER_RE.match(m.group(0))]
    toks: list[str] = []

    def repl(m: re.Match) -> str:
        t = m.group(0)
        if GENDER_RE.match(t) and old_genders:
            t = old_genders.pop(0)
        toks.append(t)
        return f"@@P{len(toks) - 1}@@"

    masked = TOKEN_RE.sub(repl, text)
    return masked, toks


def unmask(text: str, toks: list[str]) -> tuple[str, bool]:
    used = [0] * len(toks)
    bad = [False]

    def repl(m: re.Match) -> str:
        i = int(m.group(1))
        if i < len(toks):
            used[i] += 1
            return toks[i]
        bad[0] = True
        return m.group(0)

    out = MARK_RE.sub(repl, text)
    ok = (not bad[0]) and all(u == 1 for u in used) and ("@@" not in out)
    return out, ok


HYPHEN_RE = re.compile(r"[\u2010\u2011]")
NO_SPACE_BEFORE = set("([{«„\"'—–-/:;\n\t")


def normalize_raw(masked: str, raw: str) -> str:
    """Repair formatting the model tends to break around masked tokens:
    a swallowed space before a token where the source had one (e.g. 'называется<color'),
    a swallowed space after a token before a word, and U+2010/U+2011 hyphens."""
    if not raw:
        return raw
    ctx: dict[int, tuple[bool, bool]] = {}
    for m in MARK_RE.finditer(masked):
        ctx[int(m.group(1))] = (
            m.start() > 0 and masked[m.start() - 1].isspace(),
            m.end() < len(masked) and masked[m.end()].isspace(),
        )
    out: list[str] = []
    pos = 0
    for m in MARK_RE.finditer(raw):
        i = int(m.group(1))
        before = raw[m.start() - 1] if m.start() > 0 else ""
        after = raw[m.end()] if m.end() < len(raw) else ""
        ins_b = bool(ctx.get(i, (False, False))[0] and before and not before.isspace()
                     and before not in NO_SPACE_BEFORE)
        ins_a = bool(ctx.get(i, (False, False))[1] and after and after.isalnum())
        out.append(raw[pos:m.start()])
        if ins_b:
            out.append(" ")
        out.append(m.group(0))
        if ins_a:
            out.append(" ")
        pos = m.end()
    out.append(raw[pos:])
    return HYPHEN_RE.sub("-", "".join(out))


def relevant_glossary(rows: list[dict], glossary: list[dict], limit: int = 80) -> str:
    txt = " ".join(r.get("en", "") for r in rows)
    out = []
    for g in glossary:
        en = g["en"]
        if not en:
            continue
        if re.search(r"(?<![A-Za-z])" + re.escape(en) + r"(?:s|es)?(?![A-Za-z])", txt, re.I):
            out.append(f"{en} => {g['ru']}")
    return "; ".join(out[:limit])


def forbidden_hits(text: str, glossary: list[dict]) -> list[str]:
    hits = []
    low = text.lower()
    for g in glossary:
        ru = (g.get("ru") or "").strip().lower()
        for v in g.get("forbidden", []):
            if not v:
                continue
            if v.strip().lower() == ru and ru:
                # variant differs from the canonical form only in letter case:
                # compare case-sensitively, otherwise the canonical form matches too
                if v in text:
                    hits.append(f"{g['en']}: {v}")
            elif v.lower() in low:
                hits.append(f"{g['en']}: {v}")
    return hits


def build_system(rows: list[dict], glossary: list[dict], styleguide: str,
                 characters: str, extra: str = "", fmt: str = "json") -> str:
    gl = relevant_glossary(rows, glossary)
    s = SYS_TEMPLATE.replace("__GLOSSARY__", ("Глоссарий (EN => RU; используй, если термин встречается):\n" + gl) if gl else "")
    s = s.replace("__STYLEGUIDE__", ("Стайлгайд:\n" + styleguide) if styleguide else "")
    s = s.replace("__CHARACTERS__", ("Заметки по персонажам:\n" + characters) if characters else "")
    if fmt != "json":
        s = s.replace('Верни строго JSON-объект: {"rows":[{"id":"0","ru":"..."}]} для всех строк сцены, id = номер строки ([0], [1], ...). Никакого текста вне JSON.',
                      'Верни ТОЛЬКО строки вида «0: перевод», «1: перевод», ... (id = номер строки [0], [1], ...), без JSON, без пояснений и без пустых строк между ними.')
    if extra:
        s += "\n" + extra
    return s


LINE_RE = re.compile(r"^\s*\[?(\d+)\]?\s*[:.)]\s?(.*)$")


def parse_numbered(text: str) -> dict:
    """Parse 'N: text' numbered lines (for models without reliable JSON mode)."""
    out: dict[str, str] = {}
    cur = None
    for line in text.splitlines():
        m = LINE_RE.match(line)
        if m and int(m.group(1)) < 500:
            cur = m.group(1)
            out[cur] = m.group(2).strip()
        elif cur is not None and line.strip():
            out[cur] += "\n" + line.strip()
    return {"rows": [{"id": k, "ru": v} for k, v in out.items()]}


def call_llm(system: str, user: str, api_key: str, endpoint: str, model: str,
             temperature: float = 0.2, max_tokens: int = 6000,
             response_format: bool = True, reasoning_effort: str | None = None) -> tuple[dict, int]:
    payload = {
        "model": model,
        "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
        "temperature": temperature,
        "max_tokens": max_tokens,
    }
    if response_format:
        payload["response_format"] = {"type": "json_object"}
    if reasoning_effort:
        payload["reasoning_effort"] = reasoning_effort
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(endpoint, data=body, method="POST")
    req.add_header("Content-Type", "application/json")
    req.add_header("api-key", api_key)
    req.add_header("Authorization", "Bearer " + api_key)
    last_err = None
    for attempt in range(5):
        try:
            with urllib.request.urlopen(req, timeout=240) as r:
                data = json.loads(r.read().decode("utf-8"))
            content = data["choices"][0]["message"].get("content") or ""
            usage = int((data.get("usage") or {}).get("total_tokens", 0) or 0)
            if response_format:
                return json.loads(content), usage
            return parse_numbered(content), usage
        except urllib.error.HTTPError as e:
            last_err = f"HTTP {e.code}"
            if e.code in (429, 500, 502, 503, 504):
                time.sleep(3 * (attempt + 1) + 2)
                continue
            raise
        except Exception as e:  # JSON / timeout
            last_err = repr(e)
            time.sleep(2)
    raise RuntimeError(f"LLM call failed: {last_err}")


def check_line(en: str, old: str, raw: str, toks: list[str], glossary: list[dict]) -> tuple[str | None, str | None]:
    """Return (new_text, None) if valid else (None, reason)."""
    new, tok_ok = unmask(raw or "", toks)
    if not tok_ok:
        return None, "token_invalid"
    if not new.strip():
        return None, "empty"
    # length sanity vs EN (Cyrillic is usually a bit longer than English)
    if len(en) >= 20 and len(new) < 0.22 * len(en):
        return None, "too_short"
    if len(en) >= 20 and len(new) > 3.5 * len(en):
        return None, "too_long"
    hits = forbidden_hits(new, glossary)
    if hits:
        return None, "forbidden:" + ";".join(hits)
    return new, None


def translate_batch(rows: list[dict], glossary: list[dict], styleguide: str, characters: str,
                    api_key: str, endpoint: str, model: str,
                    response_format: bool = True, max_tokens: int = 6000,
                    reasoning_effort: str | None = None, extra_prompt: str = "") -> tuple[list[dict], int]:
    """rows: list with keys id,en,old,group. Returns (results, total_usage)."""
    results: list[dict] = []
    total_usage = 0

    masked = []
    all_toks = []
    for r in rows:
        m, toks = mask_text(r.get("en", ""), r.get("old", "") or "")
        masked.append(m)
        all_toks.append(toks)

    lines = [f"[{i}]\n{m}" for i, m in enumerate(masked)]
    user = "Сцена (последовательные реплики):\n" + "\n".join(lines)
    system = build_system(rows, glossary, styleguide, characters, extra=extra_prompt,
                          fmt="json" if response_format else "lines")

    try:
        parsed, usage = call_llm(system, user, api_key, endpoint, model, max_tokens=max_tokens,
                                 response_format=response_format, reasoning_effort=reasoning_effort)
        total_usage += usage
        got = {str(x.get("id")): x.get("ru", "") for x in (parsed.get("rows") or [])}
    except Exception as e:
        got = {}
        err_all = str(e)

    valid: list[dict] = []
    bad_idx: list[int] = []
    for i, r in enumerate(rows):
        raw = got.get(str(i), "") if got else ""
        raw = normalize_raw(masked[i], raw)
        new, err = check_line(r.get("en", ""), r.get("old", "") or "", raw, all_toks[i], glossary)
        if new is not None:
            results.append({"id": r.get("id"), "group": r.get("group"), "en": r.get("en"),
                            "old": r.get("old"), "new": new, "ok": True, "attempts": 1,
                            "usage": usage})
        else:
            bad_idx.append(i)

    # retry each invalid line individually (up to 2 attempts)
    for i in bad_idx:
        r = rows[i]
        toks = all_toks[i]
        err = None
        for attempt in range(1, 3):
            try:
                sys_i = build_system([r], glossary, styleguide, characters, extra=extra_prompt,
                                     fmt="json" if response_format else "lines")
                parsed, usage = call_llm(sys_i, f"[0]\n{masked[i]}", api_key, endpoint, model, temperature=0.0,
                                         max_tokens=max_tokens, response_format=response_format,
                                         reasoning_effort=reasoning_effort)
                total_usage += usage
                rows_out = parsed.get("rows") or []
                raw = ""
                if rows_out:
                    raw = str(rows_out[0].get("ru", ""))
                raw = normalize_raw(masked[i], raw)
                new, err = check_line(r.get("en", ""), r.get("old", "") or "", raw, toks, glossary)
                if new is not None:
                    results.append({"id": r.get("id"), "group": r.get("group"), "en": r.get("en"),
                                    "old": r.get("old"), "new": new, "ok": True, "attempts": attempt + 1,
                                    "usage": usage})
                    break
            except Exception:
                time.sleep(2)
        else:
            results.append({"id": r.get("id"), "group": r.get("group"), "en": r.get("en"),
                            "old": r.get("old"), "new": None, "ok": False, "error": err or "invalid",
                            "attempts": 3, "usage": 0})
    return results, total_usage


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rows", required=True, help="Input JSONL with id,en,old,group,order")
    ap.add_argument("--out", required=True, help="Output JSONL (appended; processed ids are skipped)")
    ap.add_argument("--glossary", default=os.path.join(os.path.dirname(__file__), "..", "docs", "lockit", "glossary.tsv"))
    ap.add_argument("--styleguide", default=os.path.join(os.path.dirname(__file__), "..", "docs", "lockit", "STYLEGUIDE.md"))
    ap.add_argument("--characters", default=os.path.join(os.path.dirname(__file__), "..", "docs", "lockit", "CHARACTERS.md"))
    ap.add_argument("--endpoint", default=None,
                    help="Chat completions URL (default: $AZURE_OPENAI_ENDPOINT + /openai/v1/chat/completions)")
    ap.add_argument("--model", default=DEFAULT_MODEL)
    ap.add_argument("--api-key-env", default="AZURE_OPENAI_API_KEY",
                    help="env var with the API key (default AZURE_OPENAI_API_KEY; e.g. NGHHHH_API_KEY for gpt-oss)")
    ap.add_argument("--batch", type=int, default=25, help="max lines per request")
    ap.add_argument("--max-chars", type=int, default=3000,
                    help="soft cap on total EN chars per request (long rows get fewer lines per batch)")
    ap.add_argument("--output-format", choices=["json", "lines"], default="json",
                    help="json = response_format json_object; lines = plain 'N: text' (for gpt-oss etc.)")
    ap.add_argument("--max-tokens", type=int, default=6000)
    ap.add_argument("--reasoning-effort", choices=["low", "medium", "high"], default=None,
                    help="only for reasoning models (gpt-oss); low saves the token budget for output")
    ap.add_argument("--workers", type=int, default=1,
                    help="number of in-flight batch requests (parallel threads); 1 = sequential")
    ap.add_argument("--extra-prompt", default="", help="extra text appended to the system prompt")
    ap.add_argument("--extra-prompt-file", default=None, help="file whose text is appended to the system prompt")
    ap.add_argument("--limit", type=int, default=None, help="max rows to process")
    ap.add_argument("--dry-run", action="store_true", help="print the first prompt and exit")
    args = ap.parse_args()
    endpoint = resolve_endpoint(args.endpoint)

    rows: list[dict] = []
    seq = 0
    with open(args.rows, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            r = json.loads(line)
            r.setdefault("group", "g" + str(seq))
            r.setdefault("order", seq)
            r.setdefault("old", "")
            rows.append(r)
            seq += 1
    if args.limit:
        rows = rows[:args.limit]

    done = set()
    if os.path.isfile(args.out):
        with open(args.out, encoding="utf-8") as f:
            for line in f:
                try:
                    x = json.loads(line)
                    if x.get("ok"):
                        done.add(str(x.get("id")))
                except Exception:
                    pass
    groups: dict[str, list[dict]] = {}
    for r in rows:
        if str(r.get("id")) in done:
            continue
        groups.setdefault(str(r.get("group")), []).append(r)
    for g in groups.values():
        g.sort(key=lambda x: x.get("order", 0))

    glossary = load_glossary(args.glossary)
    styleguide = read_text(args.styleguide)
    characters = read_text(args.characters)
    api_key = load_api_key(args.api_key_env)
    extra_prompt = args.extra_prompt or ""
    if args.extra_prompt_file:
        extra_prompt += "\n" + read_text(args.extra_prompt_file, limit=20000)

    print(f"rows={len(rows)} done={len(done)} groups={len(groups)} glossary={len(glossary)}", flush=True)

    if args.dry_run:
        gname = next(iter(groups))
        chunk = groups[gname][:args.batch]
        print(build_system(chunk, glossary, styleguide, characters,
                           fmt="json" if args.output_format == "json" else "lines")[:3500])
        print("\n--- user ---\n")
        for i, r in enumerate(chunk):
            m, _ = mask_text(r["en"], r.get("old") or "")
            print(f"[{i}]\n{m}")
        return

    tasks: list[tuple[int, str, int, int, list[dict], int, int]] = []
    for gi, (gname, grows) in enumerate(groups.items()):
        chunks: list[list[dict]] = []
        cur: list[dict] = []
        cur_chars = 0
        for r in grows:
            rlen = len(r.get("en") or "")
            if cur and (len(cur) >= args.batch or cur_chars + rlen > args.max_chars):
                chunks.append(cur)
                cur, cur_chars = [], 0
            cur.append(r)
            cur_chars += rlen
        if cur:
            chunks.append(cur)
        processed = 0
        for ci, chunk in enumerate(chunks):
            processed += len(chunk)
            tasks.append((gi, gname, ci, len(chunks), chunk, processed, len(grows)))
    print(f"batches={len(tasks)} workers={args.workers} pending_chars={sum(len(r.get('en') or '') for t in tasks for r in t[4])}",
          flush=True)

    total_usage = 0
    ok_n = bad_n = 0
    t0 = time.time()
    workers = max(1, args.workers)
    with open(args.out, "a", encoding="utf-8", newline="\n") as out_f:
        def consume(meta, res, usage):
            nonlocal total_usage, ok_n, bad_n
            gi, gname, ci, nchunks, chunk, processed, nrows = meta
            total_usage += usage
            for x in res:
                out_f.write(json.dumps(x, ensure_ascii=False) + "\n")
                if x.get("ok"):
                    ok_n += 1
                else:
                    bad_n += 1
            out_f.flush()
            print(f"[{gi + 1}/{len(groups)}] {gname} batch {ci + 1}/{nchunks} "
                  f"(rows {processed}/{nrows}): ok={sum(1 for x in res if x.get('ok'))}/{len(res)} "
                  f"usg={usage} t={time.time() - t0:.0f}s", flush=True)

        if workers == 1:
            for task in tasks:
                chunk = task[4]
                res, usage = translate_batch(chunk, glossary, styleguide, characters,
                                             api_key, endpoint, args.model,
                                             response_format=(args.output_format == "json"),
                                             max_tokens=args.max_tokens,
                                             reasoning_effort=args.reasoning_effort,
                                             extra_prompt=extra_prompt)
                consume(task, res, usage)
        else:
            from concurrent.futures import ThreadPoolExecutor, as_completed
            with ThreadPoolExecutor(max_workers=workers) as ex:
                futs = {}
                for task in tasks:
                    chunk = task[4]
                    fut = ex.submit(translate_batch, chunk, glossary, styleguide, characters,
                                    api_key, endpoint, args.model,
                                    args.output_format == "json",
                                    args.max_tokens, args.reasoning_effort, extra_prompt)
                    futs[fut] = task
                for fut in as_completed(futs):
                    task = futs[fut]
                    try:
                        res, usage = fut.result()
                    except Exception as e:
                        print("batch failed (will be retried):", repr(e)[:200], flush=True)
                        continue
                    consume(task, res, usage)
    print(f"DONE ok={ok_n} bad={bad_n} usage={total_usage} elapsed={time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
