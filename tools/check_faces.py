"""Kiểm tra luật cứng: overlay và chữ KHÔNG được che mặt người đang nói.

Usage:
    python tools/check_faces.py <project> [--step 0.1] [--tolerance 0.03]

Vùng mặt lấy từ:
  1. file đánh dấu `.cache/raw_index/<tên raw>/faces.json` do AI ghi khi xem khung hình raw:
     {"faces": [{"from": 0, "to": 7.5, "box": [x0, y0, x1, y1]}, ...]}  (giây nguồn, tọa độ 0-1 khung nguồn)
     Thời điểm nằm ngoài mọi khoảng = không có người nói trên khung (cảnh B-roll).
  2. nếu raw chưa được đánh dấu: bộ dò mặt Haar của OpenCV (chỉ khi môi trường có sẵn file model).
Vùng mặt được biến đổi theo fit/zoom/anchor của clip và độ đẩy (push) của overlay, rồi so với khung
overlay (trừ overlay full khung = cảnh chèn) và khung chữ. In các đoạn vi phạm; exit code 1 nếu có.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from aive import CACHE
from aive import model as M
from aive.ffmpeg import probe

sys.path.insert(0, str(Path(__file__).parent))
from render import source_size, wrap_lines  # noqa: E402


def face_annotations(src: str) -> list[dict]:
    f = CACHE / "raw_index" / Path(src).stem / "faces.json"
    return json.loads(f.read_text(encoding="utf-8")).get("faces", []) if f.exists() else []


_cascade = None


def detect_face(src: str, t: float) -> list[float] | None:
    """Haar cascade detection on the source frame (only if OpenCV ships the model)."""
    global _cascade
    import cv2

    if _cascade is None:
        base = getattr(getattr(cv2, "data", None), "haarcascades", "") or "."
        xml = Path(base) / "haarcascade_frontalface_default.xml"
        _cascade = cv2.CascadeClassifier(str(xml)) if xml.exists() else False
    if not _cascade:
        return None
    cap = cv2.VideoCapture(str(M.resolve_media(src)))
    cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000)
    ok, img = cap.read()
    cap.release()
    if not ok:
        return None
    h, w = img.shape[:2]
    faces = _cascade.detectMultiScale(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY), 1.1, 5, minSize=(w // 12, w // 12))
    if len(faces) == 0:
        return None
    x, y, fw, fh = max(faces, key=lambda r: r[2] * r[3])
    return [(x - fw * 0.15) / w, (y - fh * 0.35) / h, (x + fw * 1.15) / w, (y + fh * 1.2) / h]


def source_face(src: str, t: float, ann: dict, state: dict) -> list[float] | None:
    if src not in ann:
        ann[src] = face_annotations(src)
    for a in ann[src]:
        if a["from"] <= t <= a["to"]:
            return a["box"]
    if ann[src]:
        return None
    box = detect_face(src, t)
    if box is None and _cascade is False:
        state["unchecked"].add(src)
    return box


def to_frame(box, clip, W, H):
    info = probe(M.resolve_media(clip["source"]))
    sw, sh = info.width, info.height
    if clip.get("fit", "cover") == "cover":
        z = max(1.0, float(clip.get("zoom", 1.0)))
        s = max(W * z / sw, H * z / sh)
        SW, SH = sw * s, sh * s
        anchor = clip.get("anchor", "center")
        ox = 0 if anchor == "left" else SW - W if anchor == "right" else (SW - W) / 2
        oy = 0 if anchor == "top" else SH - H if anchor == "bottom" else (SH - H) / 2
    else:
        s = min(W / sw, H / sh)
        ox, oy = -(W - sw * s) / 2, -(H - sh * s) / 2
    return [box[0] * sw * s - ox, box[1] * sh * s - oy, box[2] * sw * s - ox, box[3] * sh * s - oy]


def overlay_rect(o, W, H, t=None):
    w = float(o["w"]) * W
    if o.get("h") is not None:
        h = float(o["h"]) * H
    else:
        sw, sh = source_size(o["source"])
        h = w * sh / max(1, sw)
    b = float((o.get("border") or {}).get("width") or 0)
    cx, cy = float(o["x"]) * W, float(o["y"]) * H
    anim = o.get("animation", "none")
    if t is not None and anim.startswith("slide"):  # same motion as render.py
        S, E = float(o["start"]), float(o["end"])
        ad = min(float(o.get("anim_duration") or 0.3), (E - S) / 3)
        rest = (1 - max(0.0, min(1.0, (t - S) / ad, (E - t) / ad))) ** 2
        dx, dy = {"slide-up": (0, 0.06), "slide-down": (0, -0.06), "slide-left": (0.08, 0),
                  "slide-right": (-0.08, 0)}[anim]
        if dy and float(o.get("push") or 0) > 0:
            dy_px = -(cy + h / 2) if dy < 0 else (H - cy + h / 2)
        else:
            dy_px = dy * H
        cx, cy = cx + dx * W * rest, cy + dy_px * rest
    return [cx - w / 2 - b, cy - h / 2 - b, cx + w / 2 + b, cy + h / 2 + b]


def text_rect(proj, t, W, H, push_px):
    style = {**M.DEFAULT_STYLE, **proj["styles"].get(t.get("style", "caption"), {}), **(t.get("override") or {})}
    size = float(style["size"])
    txt = str(t["text"]).upper() if style.get("uppercase") else str(t["text"])
    lines = wrap_lines(txt, int(style.get("max_chars_per_line") or 0))
    block_h = size * 1.25 * len(lines)
    width = min(W, max(len(ln) for ln in lines) * size * 0.55 + 2 * float(style.get("border_width") or 0))
    pos, margin = style.get("position", "bottom"), float(style.get("margin", 0.15))
    y = H * margin if pos == "top" else (H - block_h) / 2 if pos == "center" else H - H * margin - block_h
    if pos != "top":  # same rule as render.py: bottom/center text rides down with the pushed main track
        y += min(max(0.0, H * 0.95 - (y + block_h)), push_px)
    pad = float(style.get("box_padding") or 0) if style.get("box") else 0
    return [(W - width) / 2 - pad, y - pad, (W + width) / 2 + pad, y + block_h + pad]


def inter(a, b):
    return max(0, min(a[2], b[2]) - max(a[0], b[0])) * max(0, min(a[3], b[3]) - max(a[1], b[1]))


def check(project: str, step: float = 0.1, tol: float = 0.03, log=print) -> list[dict]:
    proj = M.normalize(M.load(M.project_path(project)))
    W, H = int(proj["settings"]["width"]), int(proj["settings"]["height"])
    rows, total = M.layout(proj)
    ann: dict = {}
    state = {"unchecked": set()}
    hits: dict[str, list[float]] = {}
    no_face = 0
    n = int(total / step)
    for k in range(n + 1):
        t = round(k * step, 3)
        row = next((r for r in reversed(rows) if r["start"] <= t < r["end"]), None)
        if row is None:
            continue
        c = row["clip"]
        st = float(c["in"]) + (t - row["start"]) * float(c.get("speed", 1))
        box = source_face(c["source"], st, ann, state)
        if box is None:
            no_face += 1
            continue
        push_px = M.push_at(proj, t) * H
        f = to_frame(box, c, W, H)
        f = [f[0], f[1] + push_px, f[2], f[3] + push_px]
        area = max(1.0, (f[2] - f[0]) * (f[3] - f[1]))
        for o in proj["overlay"]:
            if not (float(o["start"]) <= t <= float(o["end"])):
                continue
            if float(o["w"]) >= 0.98 and o.get("h") is not None and float(o["h"]) >= 0.98:
                continue  # full-frame cutaway: the speaker is not on screen
            if inter(f, overlay_rect(o, W, H, t)) / area > tol:
                hits.setdefault(o["id"], []).append(t)
        for tx in proj["text"]:
            if float(tx["start"]) <= t <= float(tx["end"]) and \
                    inter(f, text_rect(proj, tx, W, H, push_px)) / area > tol:
                hits.setdefault(tx["id"], []).append(t)
    out = []
    for iid, ts in hits.items():
        a = b = ts[0]
        for t in ts[1:] + [None]:
            if t is not None and t - b <= step * 1.5:
                b = t
                continue
            out.append({"id": iid, "start": a, "end": b})
            if t is not None:
                a = b = t
    out.sort(key=lambda h: h["start"])
    log(f"Đã kiểm tra {n + 1} mốc (mỗi {step}s); {no_face} mốc không có mặt người nói trên khung.")
    for src in sorted(state["unchecked"]):
        log(f"  CHÚ Ý: {src} chưa có faces.json và không có bộ dò mặt → chưa kiểm tra được. "
            f"Hãy ghi .cache/raw_index/{Path(src).stem}/faces.json")
    return out


def main():
    ap = argparse.ArgumentParser(description="Kiểm tra overlay/chữ có che mặt người nói không")
    ap.add_argument("project")
    ap.add_argument("--step", type=float, default=0.1)
    ap.add_argument("--tolerance", type=float, default=0.03, help="tỉ lệ diện tích mặt bị che cho phép")
    a = ap.parse_args()
    bad = check(a.project, a.step, a.tolerance)
    if not bad:
        print("OK: không có overlay hay chữ nào che mặt.")
        return
    print(f"VI PHẠM ({len(bad)} đoạn):")
    for h in bad:
        print(f"  {h['id']:6} che mặt {h['start']:.1f}s - {h['end']:.1f}s")
    sys.exit(1)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    main()
