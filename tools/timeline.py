"""Create / inspect / edit a project timeline (projects/<name>/project.json).

Examples:
    timeline.py demo init --aspect 9:16 --template VlogNhanh
    timeline.py demo add-clip --source RawVideos/a.mp4 --in 3.2 --out 5.8 --note hook
    timeline.py demo add-clip --source RawVideos/b.mp4 --in 0 --out 2 --transition fade:0.3
    timeline.py demo add-text --text "Xin chào" --start 0 --end 2
    timeline.py demo add-overlay --source RawVideos/screen.mp4 --start 3 --end 8 --preset top-half
    timeline.py demo add-overlay --source Assets/logo.png --start 0 --end 2 --preset sticker --y 0.2
    timeline.py demo split v2 --at 1.0 --timeline
    timeline.py demo trim v1 --end-delta -0.5
    timeline.py demo set v1 speed=1.5 zoom=1.2 transition=none color.saturation=1.2
    timeline.py demo set-setting fade_out=0.5 styles.caption.size=72
    timeline.py demo import draft.json         # thay toàn bộ timeline bằng bản nháp
    timeline.py demo show
"""
from __future__ import annotations

import argparse
import copy
import json
import sys

from aive import model as M
from aive.ffmpeg import probe

ASPECTS = {"9:16": (1080, 1920), "16:9": (1920, 1080), "1:1": (1080, 1080), "4:5": (1080, 1350)}

# geometry presets for overlays (x, y = centre; w, h = fraction of the frame)
OVERLAY_PRESETS = {
    "full": {"x": 0.5, "y": 0.5, "w": 1.0, "h": 1.0, "fit": "cover"},
    "top-half": {"x": 0.5, "y": 0.25, "w": 1.0, "h": 0.5, "fit": "cover"},
    "bottom-half": {"x": 0.5, "y": 0.75, "w": 1.0, "h": 0.5, "fit": "cover"},
    "top-card": {"x": 0.5, "y": 0.24, "w": 0.9, "h": 0.34, "fit": "cover", "radius": 36,
                 "animation": "slide-down"},
    "bottom-card": {"x": 0.5, "y": 0.74, "w": 0.84, "h": 0.4, "fit": "cover", "radius": 44,
                    "animation": "slide-up"},
    "screenshot": {"x": 0.5, "y": 0.27, "w": 0.86, "h": None, "radius": 24, "border": {"width": 6, "color": "white"},
                   "animation": "slide-down"},
    "sticker": {"x": 0.5, "y": 0.3, "w": 0.32, "h": None, "animation": "slide-up"},
    # khung minh họa phía trên: video chính bị đẩy xuống cùng lúc để không che mặt người nói
    "top-illus": {"x": 0.5, "y": 0.19, "w": 1.0, "h": 0.38, "fit": "cover", "animation": "slide-down",
                  "anim_duration": 0.35, "push": 0.2},
    "pip": {"x": 0.77, "y": 0.2, "w": 0.36, "h": 0.24, "fit": "cover", "radius": 28,
            "border": {"width": 5, "color": "white"}, "animation": "fade"},
}


def parse_border(s: str | None):
    if s in (None, "", "none", "0"):
        return None
    if isinstance(s, dict):
        return s
    w, _, c = str(s).partition(":")
    return {"width": float(w), "color": c or "white"}


def parse_value(v: str):
    try:
        return json.loads(v)
    except json.JSONDecodeError:
        return v


def set_path(obj: dict, dotted: str, value):
    keys = dotted.split(".")
    for k in keys[:-1]:
        if obj.get(k) is None:
            obj[k] = {}
        obj = obj[k]
    obj[keys[-1]] = value


def fmt(t: float) -> str:
    return f"{t:6.2f}"


def show(proj: dict, as_json: bool = False):
    if as_json:
        print(json.dumps(proj, ensure_ascii=False, indent=2))
        return
    rows, total = M.layout(proj)
    s = proj["settings"]
    print(f"Project: {proj.get('name')}  | template: {proj.get('template')}  | revision: {proj.get('revision')}")
    print(f"Khung: {s['width']}x{s['height']} @{s['fps']}fps | tổng: {total:.2f}s | "
          f"fade_in {s.get('fade_in')} fade_out {s.get('fade_out')} | color {s.get('color')}")
    print(f"\nVIDEO ({len(rows)} clip)  [start-end trên timeline | nguồn in-out]")
    for i, r in enumerate(rows):
        c = r["clip"]
        extra = []
        if c.get("speed", 1) != 1:
            extra.append(f"speed={c['speed']}")
        if c.get("volume", 1) != 1:
            extra.append(f"vol={c['volume']}")
        if c.get("fit") != "cover":
            extra.append(f"fit={c['fit']}")
        if c.get("zoom", 1) != 1:
            extra.append(f"zoom={c['zoom']}")
        if c.get("transition"):
            extra.append(f"tr={c['transition']['type']}:{c['transition']['duration']}")
        if c.get("color"):
            extra.append(f"color={c['color']}")
        print(f" {i:>2} {c['id']:<5}{fmt(r['start'])}-{fmt(r['end'])} ({r['dur']:.2f}s) | "
              f"{c['source']} {c['in']:.2f}-{c['out']:.2f} {' '.join(extra)}"
              f"{'  # ' + c['note'] if c.get('note') else ''}")
    print(f"\nOVERLAY ({len(proj['overlay'])})  [lớp sau đè lên lớp trước]")
    for o in proj["overlay"]:
        geo = f"x={o['x']} y={o['y']} w={o['w']} h={o['h']}"
        extra = [f"fit={o['fit']}"] if o.get("h") is not None else []
        for k in ("radius", "rotate"):
            if o.get(k):
                extra.append(f"{k}={o[k]}")
        if o.get("border"):
            extra.append(f"border={o['border']}")
        if float(o.get("opacity", 1)) != 1:
            extra.append(f"opacity={o['opacity']}")
        if o.get("animation") != "none":
            extra.append(f"anim={o['animation']}")
        src = o["source"] + (f" in={o['in']}" if o.get("in") else "")
        print(f"    {o['id']:<5}{fmt(o['start'])}-{fmt(o['end'])} | {src} | {geo} {' '.join(extra)}"
              f"{'  # ' + o['note'] if o.get('note') else ''}")
    print(f"\nTEXT ({len(proj['text'])})")
    for t in sorted(proj["text"], key=lambda x: x["start"]):
        ov = f" override={t['override']}" if t.get("override") else ""
        print(f"    {t['id']:<5}{fmt(t['start'])}-{fmt(t['end'])} [{t['style']}] {t['text']!r}{ov}")
    print(f"\nAUDIO ({len(proj['audio'])})")
    for a in proj["audio"]:
        print(f"    {a['id']:<5}start {a['start']} end {a['end']} | {a['source']} in={a.get('in', 0)} "
              f"vol={a['volume']} fade {a['fade_in']}/{a['fade_out']}{' loop' if a.get('loop') else ''}")
    print(f"\nSTYLES: {', '.join(proj['styles'])}")


def clip_at_timeline(proj: dict, t: float):
    rows, _ = M.layout(proj)
    for r in rows:
        if r["start"] <= t < r["end"]:
            return r
    raise M.TimelineError(f"Không có clip nào ở thời điểm {t}s")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("project", help="tên project hoặc đường dẫn project.json")
    ap.add_argument("--expect-revision", type=int, help="từ chối ghi nếu revision hiện tại khác số này")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("init", help="tạo project mới")
    p.add_argument("--aspect", choices=list(ASPECTS), default="9:16")
    p.add_argument("--width", type=int)
    p.add_argument("--height", type=int)
    p.add_argument("--fps", type=float, default=30)
    p.add_argument("--template")
    p.add_argument("--force", action="store_true", help="ghi đè nếu đã có")

    p = sub.add_parser("show", help="xem timeline")
    p.add_argument("--json", action="store_true")
    sub.add_parser("validate", help="kiểm tra lỗi")

    p = sub.add_parser("add-clip", help="thêm clip vào track video")
    p.add_argument("--source", required=True)
    p.add_argument("--in", dest="tin", type=float, required=True)
    p.add_argument("--out", dest="tout", type=float, required=True)
    p.add_argument("--at", type=int, help="vị trí chèn (mặc định: cuối)")
    p.add_argument("--speed", type=float, default=1.0)
    p.add_argument("--volume", type=float, default=1.0)
    p.add_argument("--fit", choices=sorted(M.FITS), default="cover")
    p.add_argument("--zoom", type=float, default=1.0)
    p.add_argument("--anchor", choices=sorted(M.ANCHORS), default="center")
    p.add_argument("--transition", help="vd fade:0.3 (chuyển cảnh từ clip trước vào clip này)")
    p.add_argument("--note", default="")

    p = sub.add_parser("add-text", help="thêm chữ/phụ đề")
    p.add_argument("--text", required=True)
    p.add_argument("--start", type=float, required=True)
    p.add_argument("--end", type=float, required=True)
    p.add_argument("--style", default="caption")
    p.add_argument("--set", nargs="*", default=[], metavar="KEY=VAL", help="override style, vd size=80")

    p = sub.add_parser("add-audio", help="thêm nhạc nền / SFX")
    p.add_argument("--source", required=True)
    p.add_argument("--start", type=float, default=0.0)
    p.add_argument("--end", type=float)
    p.add_argument("--in", dest="tin", type=float, default=0.0)
    p.add_argument("--volume", type=float, default=0.3)
    p.add_argument("--fade-in", type=float, default=0.0)
    p.add_argument("--fade-out", type=float, default=1.0)
    p.add_argument("--loop", action="store_true")
    p.add_argument("--role", choices=["music", "voice", "sfx"], default="music",
                   help="voice = lời thoại (captions.py sẽ tạo phụ đề từ track này)")

    p = sub.add_parser("add-overlay", help="đè ảnh / video / khối màu lên video (chia khung, khung bo góc, sticker)")
    p.add_argument("--source", required=True, help="file ảnh/video, hoặc color:#RRGGBB (khối màu)")
    p.add_argument("--start", type=float, required=True, help="giây trên timeline")
    p.add_argument("--end", type=float, required=True)
    p.add_argument("--preset", choices=sorted(OVERLAY_PRESETS), help="bộ vị trí dựng sẵn (tham số khác ghi đè)")
    p.add_argument("--in", dest="tin", type=float, help="giây bắt đầu trong video nguồn")
    p.add_argument("--speed", type=float)
    p.add_argument("--x", type=float, help="tâm theo chiều ngang, 0-1")
    p.add_argument("--y", type=float, help="tâm theo chiều dọc, 0-1")
    p.add_argument("--w", type=float, help="rộng, tỉ lệ khung (1 = full)")
    p.add_argument("--h", type=float, help="cao, tỉ lệ khung (bỏ trống = giữ tỉ lệ nguồn)")
    p.add_argument("--fit", choices=sorted(M.OVERLAY_FITS))
    p.add_argument("--radius", type=float, help="bo góc (px trên khung 1080)")
    p.add_argument("--border", help="viền, vd 6:white")
    p.add_argument("--opacity", type=float)
    p.add_argument("--rotate", type=float, help="độ")
    p.add_argument("--animation", choices=sorted(M.OVERLAY_ANIMS))
    p.add_argument("--anim-duration", type=float)
    p.add_argument("--push", type=float, help="đẩy video chính xuống (tỉ lệ chiều cao khung) khi overlay hiện")
    p.add_argument("--note", default="")

    p = sub.add_parser("remove", help="xóa item theo id")
    p.add_argument("ids", nargs="+")

    p = sub.add_parser("trim", help="cắt đầu/cuối clip (giây nguồn)")
    p.add_argument("id")
    p.add_argument("--in", dest="tin", type=float, help="đặt in mới")
    p.add_argument("--out", dest="tout", type=float, help="đặt out mới")
    p.add_argument("--start-delta", type=float, help="cộng vào in (dương = cắt bớt đầu)")
    p.add_argument("--end-delta", type=float, help="cộng vào out (âm = cắt bớt cuối)")

    p = sub.add_parser("split", help="tách clip làm 2")
    p.add_argument("id", nargs="?", help="id clip (bỏ trống nếu dùng --timeline)")
    p.add_argument("--at", type=float, required=True, help="thời điểm tách (giây nguồn, hoặc timeline nếu --timeline)")
    p.add_argument("--timeline", action="store_true", help="--at là thời gian trên timeline")

    p = sub.add_parser("move", help="đổi thứ tự clip video / lớp overlay")
    p.add_argument("id")
    p.add_argument("--to", type=int, required=True)

    p = sub.add_parser("shift", help="dời text/overlay/audio theo thời gian")
    p.add_argument("ids", nargs="+")
    p.add_argument("--by", type=float, required=True)

    p = sub.add_parser("set", help="đổi thuộc tính item: set v1 speed=1.5 transition=fade:0.3")
    p.add_argument("id")
    p.add_argument("pairs", nargs="+", metavar="KEY=VAL")

    p = sub.add_parser("set-setting", help="đổi settings/styles: fade_out=0.5 styles.caption.size=72")
    p.add_argument("pairs", nargs="+", metavar="KEY=VAL")

    p = sub.add_parser("import", help="thay timeline bằng file JSON nháp (giữ name, cộng revision)")
    p.add_argument("file")

    sub.add_parser("history", help="liệt kê các revision đã lưu")
    sub.add_parser("undo", help="quay về revision ngay trước (lưu thành revision mới)")
    p = sub.add_parser("restore", help="khôi phục một revision cũ (lưu thành revision mới)")
    p.add_argument("rev", type=int)

    a = ap.parse_args()
    path = M.project_path(a.project)

    if a.cmd == "init":
        if path.exists() and not a.force:
            raise M.TimelineError(f"Project đã tồn tại: {path} (dùng --force để ghi đè)")
        w, h = ASPECTS[a.aspect]
        proj = M.new_project(path.parent.name, a.width or w, a.height or h, a.fps, a.template)
        M.save(path, proj)
        print(f"Đã tạo {path}")
        return

    proj = M.normalize(M.load(path))
    rev = proj.get("revision", 0)
    if a.expect_revision is not None and a.expect_revision != rev:
        raise M.TimelineError(f"revision hiện tại là {rev}, không phải {a.expect_revision}. Đọc lại rồi sửa.")

    if a.cmd == "show":
        show(proj, a.json)
        return
    if a.cmd == "validate":
        errors, warnings = M.validate(proj)
        for w in warnings:
            print(f"cảnh báo: {w}")
        for e in errors:
            print(f"LỖI: {e}")
        print("OK" if not errors else f"{len(errors)} lỗi")
        sys.exit(1 if errors else 0)

    hist = path.parent / ".history"
    if a.cmd == "history":
        for f in sorted(hist.glob("*.json")) if hist.exists() else []:
            h = json.loads(f.read_text(encoding="utf-8"))
            _, tot = M.layout(M.normalize(h))
            print(f"rev {h.get('revision'):>4}  {h.get('updated_at', '')}  {len(h['video'])} clip, "
                  f"{len(h['text'])} text, {tot:.2f}s")
        print(f"rev {rev:>4}  (hiện tại)")
        return

    msg = ""
    if a.cmd in ("undo", "restore"):
        target = rev - 1 if a.cmd == "undo" else a.rev
        f = hist / f"{target:05d}.json"
        if not f.exists():
            raise M.TimelineError(f"Không còn lưu revision {target} (xem: timeline.py {a.project} history)")
        proj = M.normalize(json.loads(f.read_text(encoding="utf-8")))
        proj["revision"] = rev
        msg = f"Khôi phục trạng thái revision {target}"
    elif a.cmd == "add-clip":
        probe(M.resolve_media(a.source))  # fail early if unreadable
        clip = {"id": M._next_id(proj["video"], "v"), "source": a.source.replace("\\", "/"),
                "in": a.tin, "out": a.tout, "speed": a.speed, "volume": a.volume, "fit": a.fit,
                "zoom": a.zoom, "anchor": a.anchor, "transition": M.parse_transition(a.transition),
                "color": None, "note": a.note}
        proj["video"].insert(a.at if a.at is not None else len(proj["video"]), clip)
        msg = f"Thêm clip {clip['id']}"
    elif a.cmd == "add-text":
        override = {}
        for kv in a.set:
            k, _, v = kv.partition("=")
            override[k] = parse_value(v)
        t = {"id": M._next_id(proj["text"], "t"), "text": a.text, "start": a.start, "end": a.end,
             "style": a.style, "override": override}
        proj["text"].append(t)
        msg = f"Thêm text {t['id']}"
    elif a.cmd == "add-audio":
        probe(M.resolve_media(a.source))
        au = {"id": M._next_id(proj["audio"], "a"), "source": a.source.replace("\\", "/"), "in": a.tin,
              "start": a.start, "end": a.end, "volume": a.volume, "fade_in": a.fade_in,
              "fade_out": a.fade_out, "loop": a.loop, "role": a.role}
        proj["audio"].append(au)
        msg = f"Thêm audio {au['id']}"
    elif a.cmd == "add-overlay":
        src = a.source.replace("\\", "/")
        if not src.startswith("color:") and M.Path(src).suffix.lower() not in M.IMAGE_EXT:
            probe(M.resolve_media(src))
        o = {**copy.deepcopy(M.OVERLAY_DEFAULTS), **copy.deepcopy(OVERLAY_PRESETS.get(a.preset, {}))}
        given = {"in": a.tin, "speed": a.speed, "x": a.x, "y": a.y, "w": a.w, "fit": a.fit, "radius": a.radius,
                 "opacity": a.opacity, "rotate": a.rotate, "animation": a.animation,
                 "anim_duration": a.anim_duration, "push": a.push}
        o.update({k: v for k, v in given.items() if v is not None})
        if a.h is not None:
            o["h"] = a.h
        if a.border is not None:
            o["border"] = parse_border(a.border)
        o.update(id=M._next_id(proj["overlay"], "o"), source=src, start=a.start, end=a.end, note=a.note)
        proj["overlay"].append(o)
        msg = f"Thêm overlay {o['id']}"
    elif a.cmd == "remove":
        for i in a.ids:
            key, idx, _ = M.find(proj, i)
            proj[key].pop(idx)
        msg = f"Đã xóa {', '.join(a.ids)}"
    elif a.cmd == "trim":
        key, _, c = M.find(proj, a.id)
        if key != "video":
            raise M.TimelineError("trim chỉ dùng cho clip video; text/audio dùng set start=/end=")
        if a.tin is not None:
            c["in"] = a.tin
        if a.tout is not None:
            c["out"] = a.tout
        if a.start_delta:
            c["in"] = round(float(c["in"]) + a.start_delta, 4)
        if a.end_delta:
            c["out"] = round(float(c["out"]) + a.end_delta, 4)
        msg = f"{a.id}: in={c['in']} out={c['out']}"
    elif a.cmd == "split":
        if a.timeline:
            r = clip_at_timeline(proj, a.at) if not a.id else next(
                x for x in M.layout(proj)[0] if x["clip"]["id"] == a.id)
            c = r["clip"]
            src_t = float(c["in"]) + (a.at - r["start"]) * float(c.get("speed", 1))
        else:
            if not a.id:
                raise M.TimelineError("cần id clip khi không dùng --timeline")
            _, _, c = M.find(proj, a.id)
            src_t = a.at
        if not float(c["in"]) < src_t < float(c["out"]):
            raise M.TimelineError(f"Điểm tách {src_t:.2f}s nằm ngoài clip {c['id']} ({c['in']}-{c['out']})")
        idx = proj["video"].index(c)
        c2 = copy.deepcopy(c)
        c2["id"] = M._next_id(proj["video"], "v")
        c2["in"], c2["transition"] = round(src_t, 4), None
        c["out"] = round(src_t, 4)
        proj["video"].insert(idx + 1, c2)
        msg = f"Tách {c['id']} → {c['id']} + {c2['id']} tại {src_t:.2f}s nguồn"
    elif a.cmd == "move":
        key, idx, c = M.find(proj, a.id)
        if key not in ("video", "overlay"):
            raise M.TimelineError("move dùng cho clip video (thứ tự) và overlay (lớp); text/audio dùng shift")
        proj[key].pop(idx)
        proj[key].insert(max(0, min(a.to, len(proj[key]))), c)
        msg = f"Chuyển {a.id} tới vị trí {a.to}"
    elif a.cmd == "shift":
        for i in a.ids:
            key, _, it = M.find(proj, i)
            if key == "video":
                raise M.TimelineError("shift dùng cho text/audio; clip video dùng move/trim")
            it["start"] = round(max(0.0, float(it["start"]) + a.by), 4)
            if it.get("end") is not None:
                it["end"] = round(float(it["end"]) + a.by, 4)
        msg = f"Dời {', '.join(a.ids)} {a.by:+}s"
    elif a.cmd == "set":
        _, _, it = M.find(proj, a.id)
        for kv in a.pairs:
            k, _, v = kv.partition("=")
            if k == "transition":
                val = M.parse_transition(v)
            elif k == "border":
                val = parse_border(v)
            elif k in ("text", "source", "note", "style", "id"):
                val = v[1:-1] if len(v) > 1 and v[0] == v[-1] == '"' else v
            else:
                val = parse_value(v)
            set_path(it, k, val)
        msg = f"{a.id}: {', '.join(a.pairs)}"
    elif a.cmd == "set-setting":
        for kv in a.pairs:
            k, _, v = kv.partition("=")
            if k.startswith("styles."):
                set_path(proj, k, parse_value(v))
            else:
                set_path(proj["settings"], k.removeprefix("settings."), parse_value(v))
        msg = f"settings: {', '.join(a.pairs)}"
    elif a.cmd == "import":
        with open(a.file, encoding="utf-8") as f:
            draft = json.load(f)
        name = proj.get("name")
        draft["revision"] = rev
        draft.setdefault("name", name)
        for c in draft.get("video", []):
            c["transition"] = M.parse_transition(c.get("transition"))
        proj = M.normalize(draft)
        msg = f"Import {a.file}"

    M.normalize(proj)
    errors, warnings = M.validate(proj)
    if errors:
        print("Không lưu vì timeline sẽ bị lỗi:")
        for e in errors:
            print(f"  LỖI: {e}")
        sys.exit(1)
    M.save(path, proj, expect_revision=rev)
    for w in warnings:
        print(f"cảnh báo: {w}")
    _, total = M.layout(proj)
    print(f"{msg} | revision {proj['revision']} | tổng {total:.2f}s")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    try:
        main()
    except (M.TimelineError, FileNotFoundError) as e:
        print(f"LỖI: {e}", file=sys.stderr)
        sys.exit(1)
