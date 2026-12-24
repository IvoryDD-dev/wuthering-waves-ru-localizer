#!/usr/bin/env python3
"""Shared helpers: locate the game, detect its version, load the manifest/dictionary.

Version-agnostic: nothing here embeds a game version, so the same scripts keep
working after a game update (new version directory appears -> detected).
"""
from __future__ import annotations

import csv
import hashlib
import json
import os
import re
import sys
from pathlib import Path

REPO = "IvoryDD-dev/wuthering-waves-ru-localizer"
RAW_MANIFEST_URL = f"https://raw.githubusercontent.com/{REPO}/main/manifest.json"

# Known Wuthering Waves pak AES key (public, same key used by community pak tools)
DEFAULT_PAK_KEY = "6F80948821CA338739A24D4D9F778BCAC0996B2EF2A73897A789C68AFF05174E"

# The engine only honours this exact filename for the active overlay pak.
ACTIVE_PAK_NAME = "pakchunk0-WindowsNoEditor_10000_P.pak"

_VERSION_RE = re.compile(r"^\d+\.\d+\.\d+$")


def _paks_candidates() -> list[Path]:
    out: list[Path] = []
    env = os.environ.get("WUWA_PAKS_DIR")
    if env:
        out.append(Path(env))
    for drive in ("C:", "D:", "E:"):
        for base in (
            rf"{drive}\Program Files\Wuthering Waves\Wuthering Waves Game\Client\Content\Paks",
            rf"{drive}\Program Files (x86)\Steam\steamapps\common\Wuthering Waves\Wuthering Waves Game\Client\Content\Paks",
            rf"{drive}\SteamLibrary\steamapps\common\Wuthering Waves\Wuthering Waves Game\Client\Content\Paks",
        ):
            out.append(Path(base))
    return out


def find_game_paks_dir(explicit: str | None = None) -> Path:
    """Return the game's Client/Content/Paks directory."""
    cands = ([Path(explicit)] if explicit else []) + _paks_candidates()
    for p in cands:
        if (p / "pakchunk0-WindowsNoEditor.pak").is_file():
            return p
    raise SystemExit(
        "Game Paks directory not found. Pass --paks-dir or set WUWA_PAKS_DIR "
        r"(e.g. 'C:\Program Files\Wuthering Waves\Wuthering Waves Game\Client\Content\Paks')"
    )


def detect_game_version(paks_dir: Path) -> str:
    """Detect the installed game data version (e.g. '4.0.0').

    1. Newest numeric folder under Client/Saved/Resources (4.0.0, 3.8.0, ...)
    2. launcherDownloadConfig.json bundles version
    """
    paks_dir = Path(paks_dir)
    game_root = paks_dir.parents[2]  # ...\Wuthering Waves Game
    res = game_root / "Client" / "Saved" / "Resources"

    versions: list[tuple[tuple[int, int, int], str]] = []
    if res.is_dir():
        for d in res.iterdir():
            if d.is_dir() and _VERSION_RE.match(d.name):
                versions.append((tuple(int(x) for x in d.name.split(".")), d.name))
    if versions:
        return max(versions)[1]

    cfg = game_root / "launcherDownloadConfig.json"
    if cfg.is_file():
        try:
            data = json.loads(cfg.read_text(encoding="utf-8"))
            bundles = data.get("bundles") or {}
            found = [v.get("version") for v in bundles.values() if isinstance(v, dict) and v.get("version")]
            if found:
                return max(found, key=lambda s: tuple(int(x) for x in s.split(".")))
        except Exception:
            pass
    raise SystemExit(f"Could not detect game version under {game_root}")


def load_manifest(path: str | None = None) -> dict:
    """Load manifest.json (explicit path, then next to repo, then from GitHub)."""
    candidates = []
    if path:
        candidates.append(Path(path))
    candidates.append(Path(__file__).resolve().parent.parent / "manifest.json")

    for c in candidates:
        if c.is_file():
            return json.loads(c.read_text(encoding="utf-8"))

    import urllib.request
    with urllib.request.urlopen(RAW_MANIFEST_URL, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


def manifest_entry(manifest: dict, game_version: str) -> tuple[str, dict]:
    """Pick the manifest entry for the game version (exact match, else latest)."""
    versions = manifest.get("versions") or {}
    if game_version in versions:
        return game_version, versions[game_version]
    latest = manifest.get("latest")
    if latest and latest in versions:
        print(
            f"WARNING: no entry for game {game_version}; using latest known {latest}",
            file=sys.stderr,
        )
        return latest, versions[latest]
    raise SystemExit(f"No manifest entry for game version {game_version!r}")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load_dictionary(csv_path: str | Path) -> dict[str, str]:
    """Read an en,ru dictionary CSV into a dict (UTF-8 / UTF-8-BOM)."""
    csv.field_size_limit(10_000_000)
    trans: dict[str, str] = {}
    with open(csv_path, "r", encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            en, ru = row.get("en", ""), row.get("ru", "")
            if en and ru:
                trans[en] = ru
    return trans
