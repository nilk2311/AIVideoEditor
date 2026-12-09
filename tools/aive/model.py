"""Timeline model: load / save / validate / layout of project.json."""
from __future__ import annotations

import copy
import json
import os
import re
import tempfile
import time
from pathlib import Path

from . import PROJECTS, ROOT
from .ffmpeg import probe

SCHEMA = "aive.timeline/1"
HISTORY_KEEP = 50

TRANSITIONS = {
    "fade", "fadeblack", "fadewhite", "dissolve", "wipeleft", "wiperight", "wipeup", "wipedown",
    "slideleft", "slideright", "slideup", "slidedown", "smoothleft", "smoothright", "smoothup",
    "smoothdown", "circleopen", "circleclose", "radial", "pixelize", "zoomin", "hblur", "distance",
}
FITS = {"cover", "contain", "blur"}
ANCHORS = {"center", "top", "bottom", "left", "right"}
POSITIONS = {"top", "center", "bottom"}

DEFAULT_STYLE = {
    "font": "Arial", "bold": True, "size": 64,
    "color": "white", "border_color": "black", "border_width": 4,
    "box": False, "box_color": "black@0.5", "box_padding": 16,
    "position": "bottom", "margin": 0.18, "max_chars_per_line": 26,
    "uppercase": False, "animation": "none",
}

CLIP_DEFAULTS = {
    "speed": 1.0, "volume": 1.0, "fit": "cover", "zoom": 1.0, "anchor": "center",
    "transition": None, "color": None, "note": "",
}
TEXT_DEFAULTS = {"style": "caption", "override": {}}
AUDIO_DEFAULTS = {"in": 0.0, "end": None, "volume": 1.0, "fade_in": 0.0, "fade_out": 0.0, "loop": False,
                  "role": "music"}
OVERLAY_DEFAULTS = {
    "in": 0.0, "speed": 1.0, "x": 0.5, "y": 0.5, "w": 1.0, "h": None, "fit": "cover",
    "radius": 0, "border": None, "opacity": 1.0, "rotate": 0.0,
    "animation": "none", "anim_duration": 0.3, "push": 0.0, "note": "",
}
OVERLAY_FITS = {"cover", "contain"}
OVERLAY_ANIMS = {"none", "fade", "slide-up", "slide-down", "slide-left", "slide-right"}
IMAGE_EXT = {".png", ".jpg", ".jpeg", ".webp", ".bmp"}
TRACKS = ("video", "overlay", "text", "audio")


class TimelineError(ValueError):
    pass


def new_project(name: str, width=1080, height=1920, fps=30, template: str | None = None) -> dict:
    return {
        "schema": SCHEMA,
        "revision": 0,
        "name": name,
        "template": template,
        "settings": {
            "width": width, "height": height, "fps": fps, "background": "black",
            "fade_in": 0.0, "fade_out": 0.0,
            "color": {"brightness": 0.0, "contrast": 1.0, "saturation": 1.0, "gamma": 1.0, "lut": None},
        },
        "styles": {"caption": dict(DEFAULT_STYLE)},
        "video": [], "overlay": [], "text": [], "audio": [],
    }


def project_path(name_or_path: str) -> Path:
    p = Path(name_or_path)
    if p.suffix == ".json":
        return p if p.is_absolute() else (Path.cwd() / p)
    if p.is_dir() and (p / "project.json").exists():
        return p / "project.json"
    return PROJECTS / name_or_path / "project.json"


def resolve_media(src: str) -> Path:
    p = Path(src)
    return p if p.is_absolute() else ROOT / p


def load(path: Path) -> dict:
    if not path.exists():
        raise TimelineError(f"Chưa có project: {path}. Tạo bằng: timeline.py <tên> init")
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def save(path: Path, proj: dict, expect_revision: int | None = None) -> dict:
    """Atomic save; bumps revision. Refuses if the file changed since expect_revision."""
    if path.exists() and expect_revision is not None:
        current = load(path).get("revision", 0)
        if current != expect_revision:
            raise TimelineError(
                f"project.json đã bị sửa ở nơi khác (revision {current}, bạn có {expect_revision}). "
                "Hãy đọc lại (timeline.py show) rồi sửa lại."
            )
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():  # keep history for undo / restore
        hist = path.parent / ".history"
        hist.mkdir(exist_ok=True)
        old = path.read_text(encoding="utf-8")
        old_rev = json.loads(old).get("revision", 0)
        (hist / f"{old_rev:05d}.json").write_text(old, encoding="utf-8")
        for f in sorted(hist.glob("*.json"))[:-HISTORY_KEEP]:
            f.unlink(missing_ok=True)
    proj["revision"] = int(proj.get("revision", 0)) + 1
    proj["updated_at"] = time.strftime("%Y-%m-%dT%H:%M:%S")
    fd, tmp = tempfile.mkstemp(dir=path.parent, suffix=".tmp")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(proj, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)
    return proj


# ---------------------------------------------------------------- normalisation

def _next_id(items: list[dict], prefix: str) -> str:
    nums = [int(m.group(1)) for it in items if (m := re.fullmatch(rf"{prefix}(\d+)", str(it.get("id", ""))))]
    return f"{prefix}{max(nums, default=0) + 1}"


def normalize(proj: dict) -> dict:
    """Fill defaults and missing ids (in place)."""
    proj.setdefault("schema", SCHEMA)
    proj.setdefault("revision", 0)
    base = new_project(proj.get("name", "untitled"))
    for k, v in base["settings"].items():
        proj.setdefault("settings", {}).setdefault(k, copy.deepcopy(v))
    for k, v in base["settings"]["color"].items():
        proj["settings"]["color"].setdefault(k, v)
    proj.setdefault("styles", {}).setdefault("caption", dict(DEFAULT_STYLE))
    for st in proj["styles"].values():
        for k, v in DEFAULT_STYLE.items():
            st.setdefault(k, v)
    for key, prefix, defaults in (("video", "v", CLIP_DEFAULTS), ("overlay", "o", OVERLAY_DEFAULTS),
                                  ("text", "t", TEXT_DEFAULTS), ("audio", "a", AUDIO_DEFAULTS)):
        items = proj.setdefault(key, [])
        for it in items:
            for k, v in defaults.items():
                it.setdefault(k, copy.deepcopy(v))
            if not it.get("id"):
                it["id"] = _next_id(items, prefix)
    return proj


def parse_transition(s: str | None):
    if s in (None, "", "none", "cut", "null"):
        return None
    if isinstance(s, dict):
        return s
    t, _, d = str(s).partition(":")
    return {"type": t, "duration": float(d or 0.4)}


# ---------------------------------------------------------------- layout

def clip_duration(c: dict) -> float:
    return (float(c["out"]) - float(c["in"])) / float(c.get("speed", 1.0) or 1.0)


def frames(t: float, fps: float) -> int:
    return max(1, int(round(t * fps)))


def layout(proj: dict) -> tuple[list[dict], float]:
    """Return (rows, total) where each row = {clip, start, end, dur} on the output timeline.

    Durations are snapped to whole frames so render and editor agree exactly."""
    fps = proj["settings"]["fps"]
    rows, t = [], 0.0
    for i, c in enumerate(proj["video"]):
        dur = frames(clip_duration(c), fps) / fps
        tr = c.get("transition")
        overlap = frames(tr["duration"], fps) / fps if (tr and i > 0) else 0.0
        start = t - overlap
        rows.append({"clip": c, "start": round(start, 4), "end": round(start + dur, 4), "dur": dur,
                     "overlap": overlap})
        t = start + dur
    return rows, round(t, 4)


def find(proj: dict, item_id: str) -> tuple[str, int, dict]:
    for key in TRACKS:
        for i, it in enumerate(proj.get(key, [])):
            if it.get("id") == item_id:
                return key, i, it
    raise TimelineError(f"Không có item id={item_id}")


# ---------------------------------------------------------------- validation

def validate(proj: dict, check_files: bool = True) -> tuple[list[str], list[str]]:
    errors, warnings = [], []
    s = proj["settings"]
    if int(s["width"]) % 2 or int(s["height"]) % 2:
        errors.append("settings.width/height phải là số chẵn")
    durations: dict[str, float] = {}

    def src_duration(src: str) -> float | None:
        if src not in durations:
            p = resolve_media(src)
            if not p.exists():
                errors.append(f"Không tìm thấy file: {src}")
                durations[src] = None
            else:
                try:
                    durations[src] = probe(p).duration
                except Exception as e:
                    errors.append(f"Không đọc được {src}: {e}")
                    durations[src] = None
        return durations[src]

    ids = set()
    for key in TRACKS:
        for it in proj[key]:
            if it["id"] in ids:
                errors.append(f"Trùng id: {it['id']}")
            ids.add(it["id"])

    rows, total = layout(proj)
    for i, r in enumerate(rows):
        c = r["clip"]
        cid = c["id"]
        if float(c["in"]) < 0 or float(c["out"]) <= float(c["in"]):
            errors.append(f"{cid}: cần 0 <= in < out (in={c['in']}, out={c['out']})")
        if float(c.get("speed", 1)) <= 0:
            errors.append(f"{cid}: speed phải > 0")
        if c.get("fit") not in FITS:
            errors.append(f"{cid}: fit phải là {sorted(FITS)}")
        if c.get("anchor") not in ANCHORS:
            errors.append(f"{cid}: anchor phải là {sorted(ANCHORS)}")
        if float(c.get("zoom", 1)) < 1:
            errors.append(f"{cid}: zoom phải >= 1")
        if check_files:
            d = src_duration(c["source"])
            if d is not None and float(c["out"]) > d + 0.05:
                errors.append(f"{cid}: out={c['out']} vượt độ dài nguồn {d:.2f}s ({c['source']})")
        tr = c.get("transition")
        if tr:
            if tr.get("type") not in TRANSITIONS:
                errors.append(f"{cid}: transition '{tr.get('type')}' không hỗ trợ")
            if i == 0:
                warnings.append(f"{cid}: clip đầu tiên có transition — bị bỏ qua (dùng settings.fade_in)")
            else:
                prev = rows[i - 1]["dur"]
                if r["overlap"] >= min(prev, r["dur"]):
                    errors.append(f"{cid}: transition {tr['duration']}s dài hơn clip trước/sau")
        if r["dur"] < 0.2:
            warnings.append(f"{cid}: clip rất ngắn ({r['dur']:.2f}s)")

    for t in proj["text"]:
        if t.get("style") not in proj["styles"]:
            errors.append(f"{t['id']}: style '{t.get('style')}' chưa định nghĩa trong styles")
        if float(t["end"]) <= float(t["start"]):
            errors.append(f"{t['id']}: end phải > start")
        if float(t["start"]) >= total:
            warnings.append(f"{t['id']}: bắt đầu sau khi video đã hết ({total:.2f}s)")
        if not str(t.get("text", "")).strip():
            warnings.append(f"{t['id']}: text rỗng")
    for st_name, st in proj["styles"].items():
        if st.get("position") not in POSITIONS:
            errors.append(f"styles.{st_name}.position phải là {sorted(POSITIONS)}")

    for o in proj["overlay"]:
        oid = o["id"]
        src = str(o.get("source", ""))
        if not src.startswith("color:") and check_files:
            if Path(src).suffix.lower() in IMAGE_EXT:
                if not resolve_media(src).exists():
                    errors.append(f"Không tìm thấy file: {src}")
            else:
                src_duration(src)
        if float(o["end"]) <= float(o["start"]):
            errors.append(f"{oid}: end phải > start")
        if float(o["start"]) >= total:
            warnings.append(f"{oid}: bắt đầu sau khi video đã hết ({total:.2f}s)")
        if float(o.get("w") or 0) <= 0 or (o.get("h") is not None and float(o["h"]) <= 0):
            errors.append(f"{oid}: w/h phải > 0")
        if src.startswith("color:") and o.get("h") is None:
            errors.append(f"{oid}: khối màu cần cả w và h")
        if o.get("fit") not in OVERLAY_FITS:
            errors.append(f"{oid}: fit phải là {sorted(OVERLAY_FITS)}")
        if not 0 <= float(o.get("push") or 0) <= 0.7:
            errors.append(f"{oid}: push phải trong 0..0.7 (tỉ lệ chiều cao khung)")
        if o.get("animation") not in OVERLAY_ANIMS:
            errors.append(f"{oid}: animation phải là {sorted(OVERLAY_ANIMS)}")
        if not 0 <= float(o.get("opacity", 1)) <= 1:
            errors.append(f"{oid}: opacity trong khoảng 0-1")

    for a in proj["audio"]:
        if check_files:
            src_duration(a["source"])
        if a.get("end") is not None and float(a["end"]) <= float(a["start"]):
            errors.append(f"{a['id']}: end phải > start")
    if not proj["video"]:
        warnings.append("Timeline chưa có clip nào")
    return errors, warnings


def push_windows(proj: dict, total: float | None = None) -> list[tuple[float, float, float, float]]:
    """(start, end, push fraction, ramp seconds) of every overlay that pushes the main track down."""
    out = []
    for o in proj.get("overlay", []):
        p = float(o.get("push") or 0)
        if p <= 0:
            continue
        S, E = float(o["start"]), float(o["end"])
        if total is not None:
            E = min(E, total)
        if E - S > 0.01:
            out.append((S, E, p, min(float(o.get("anim_duration") or 0.3), (E - S) / 3)))
    return out


def push_at(proj: dict, t: float) -> float:
    """How far (fraction of frame height) the main track is pushed down at timeline time t."""
    tot = 0.0
    for S, E, p, ad in push_windows(proj):
        e = max(0.0, min(1.0, (t - S) / ad, (E - t) / ad))
        tot += p * (1 - (1 - e) ** 2)
    return tot
