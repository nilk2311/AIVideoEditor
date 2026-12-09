"""Extract frames at given times (frame-accurate) — for the AI to inspect a video closely.

Usage:
    python tools/frames.py <video> --at 1.5 3.2 7         # từng ảnh riêng
    python tools/frames.py <video> --at 1.5 3.2 7 --sheet # gộp thành 1 contact sheet (tiết kiệm token)
    python tools/frames.py <video> --every 2 --sheet      # mỗi 2 giây một khung hình
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from PIL import Image

from aive import CACHE
from aive.ffmpeg import probe
from aive.sheets import contact_sheets, fmt_ts, grab_frame_exact


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("video")
    ap.add_argument("--at", type=float, nargs="*", default=[])
    ap.add_argument("--every", type=float, help="lấy mỗi N giây")
    ap.add_argument("--sheet", action="store_true", help="gộp thành contact sheet")
    ap.add_argument("--width", type=int, default=720)
    ap.add_argument("--out", help="thư mục lưu (mặc định .cache/frames/<tên video>)")
    a = ap.parse_args()

    src = Path(a.video)
    info = probe(src)
    times = list(a.at)
    if a.every:
        t = 0.0
        while t < info.duration:
            times.append(round(t, 3))
            t += a.every
    if not times:
        ap.error("cần --at hoặc --every")
    out_dir = Path(a.out) if a.out else CACHE / "frames" / src.stem
    out_dir.mkdir(parents=True, exist_ok=True)
    paths = []
    for t in times:
        t = min(t, max(0.0, info.duration - 0.05))
        paths.append(grab_frame_exact(src, t, out_dir / f"{src.stem}_{t:08.3f}.jpg", a.width))
    if a.sheet:
        ims = [Image.open(p) for p in paths]
        cols = 4 if info.width < info.height else 3
        sheets = contact_sheets(ims, [fmt_ts(t) for t in times], out_dir / "sheet", cols=cols, rows=3,
                                thumb_w=300 if cols == 4 else 400, title=src.name)
        for p in paths:
            p.unlink(missing_ok=True)
        paths = sheets
    for p in paths:
        print(p)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    main()
