"""Resolve a font name ("Arial", "Segoe UI") + bold flag to a .ttf/.otf file."""
from __future__ import annotations

import functools
import json
import os
from pathlib import Path

from . import CACHE, ROOT

FONT_DIRS = [
    ROOT / "fonts",
    Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts",
    Path(os.environ.get("LOCALAPPDATA", "")) / "Microsoft" / "Windows" / "Fonts",
    Path("/usr/share/fonts"), Path("/Library/Fonts"), Path.home() / "Library" / "Fonts",
]


@functools.lru_cache(maxsize=1)
def _index() -> dict[str, dict[str, str]]:
    """{family_lower: {style_lower: path}} — cached on disk because scanning is slow."""
    cache_file = CACHE / "font_index.json"
    files = []
    for d in FONT_DIRS:
        if d.is_dir():
            files += [p for p in d.rglob("*") if p.suffix.lower() in (".ttf", ".otf", ".ttc")]
    stamp = sum(int(p.stat().st_mtime) for p in files) + len(files)
    if cache_file.exists():
        data = json.loads(cache_file.read_text(encoding="utf-8"))
        if data.get("stamp") == stamp:
            return data["index"]
    from PIL import ImageFont

    index: dict[str, dict[str, str]] = {}
    for p in files:
        try:
            fam, style = ImageFont.truetype(str(p), 12).getname()
        except Exception:
            continue
        index.setdefault((fam or p.stem).lower(), {}).setdefault((style or "regular").lower(), str(p))
    cache_file.parent.mkdir(parents=True, exist_ok=True)
    cache_file.write_text(json.dumps({"stamp": stamp, "index": index}, ensure_ascii=False), encoding="utf-8")
    return index


def resolve_font(name: str | None, bold: bool = False) -> str:
    name = name or "Arial"
    p = Path(name)
    if p.suffix.lower() in (".ttf", ".otf", ".ttc"):
        p = p if p.is_absolute() else ROOT / p
        if p.exists():
            return str(p)
        raise FileNotFoundError(f"Không tìm thấy font: {name}")
    idx = _index()
    fam = idx.get(name.lower())
    if not fam:  # loose match
        fam = next((v for k, v in idx.items() if k.startswith(name.lower())), None)
    if not fam:
        fam = idx.get("arial") or next(iter(idx.values()), None)
        if not fam:
            raise FileNotFoundError("Không tìm thấy font nào trên máy")
    prefs = ["bold", "semibold", "black", "heavy", "regular"] if bold else ["regular", "normal", "book", "medium"]
    for st in prefs:
        if st in fam:
            return fam[st]
    return next(iter(fam.values()))


def list_families() -> list[str]:
    return sorted(_index().keys())
