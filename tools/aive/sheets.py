"""Frame grabbing and contact sheets (grids of labelled thumbnails) — token-cheap previews for AI."""
from __future__ import annotations

import math
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from .ffmpeg import run


def grab_frames_cv(path: str | Path, times: list[float], width: int = 320) -> list[Image.Image | None]:
    """Fast approximate frame grab with OpenCV (sorted seeks)."""
    cap = cv2.VideoCapture(str(path))
    out: dict[float, Image.Image | None] = {}
    for t in sorted(set(times)):
        cap.set(cv2.CAP_PROP_POS_MSEC, max(0.0, t) * 1000)
        ok, frame = cap.read()
        if not ok:
            out[t] = None
            continue
        h, w = frame.shape[:2]
        if w > width:
            frame = cv2.resize(frame, (width, int(h * width / w)), interpolation=cv2.INTER_AREA)
        out[t] = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
    cap.release()
    return [out[t] for t in times]


def grab_frame_exact(path: str | Path, t: float, dst: Path, width: int = 960) -> Path:
    """Frame-accurate grab with FFmpeg."""
    run(["-ss", f"{max(0.0, t):.3f}", "-i", str(path), "-frames:v", "1",
         "-vf", f"scale='min({width},iw)':-2", "-q:v", "3", str(dst)])
    return dst


def _font(size: int):
    for name in ("arialbd.ttf", "arial.ttf", "DejaVuSans-Bold.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


def contact_sheets(images: list[Image.Image | None], labels: list[str], out_prefix: Path,
                   cols: int = 4, rows: int = 3, thumb_w: int = 300, title: str = "") -> list[Path]:
    """Write grids of thumbnails, `cols*rows` per sheet. Returns sheet paths."""
    per = cols * rows
    paths = []
    valid = [im for im in images if im is not None]
    if not valid:
        return paths
    ar = valid[0].height / valid[0].width
    tw, th = thumb_w, int(thumb_w * ar)
    label_h, pad, head = 26, 6, (30 if title else 0)
    f_label, f_title = _font(17), _font(20)
    n_sheets = math.ceil(len(images) / per)
    for s in range(n_sheets):
        chunk = list(zip(images, labels))[s * per:(s + 1) * per]
        r = math.ceil(len(chunk) / cols)
        W = cols * (tw + pad) + pad
        H = head + r * (th + label_h + pad) + pad
        sheet = Image.new("RGB", (W, H), (24, 24, 24))
        d = ImageDraw.Draw(sheet)
        if title:
            d.text((pad, 5), f"{title}  (trang {s + 1}/{n_sheets})", fill=(255, 220, 120), font=f_title)
        for i, (im, lab) in enumerate(chunk):
            x = pad + (i % cols) * (tw + pad)
            y = head + pad + (i // cols) * (th + label_h + pad)
            if im is not None:
                im = im.copy()
                im.thumbnail((tw, th))
                sheet.paste(im, (x + (tw - im.width) // 2, y + label_h + (th - im.height) // 2))
            else:
                d.rectangle([x, y + label_h, x + tw, y + label_h + th], outline=(90, 90, 90))
            d.text((x + 2, y + 3), lab, fill=(255, 255, 255), font=f_label)
        p = out_prefix.with_name(f"{out_prefix.name}_{s + 1:02d}.jpg")
        sheet.save(p, quality=82)
        paths.append(p)
    return paths


def fmt_ts(t: float) -> str:
    m, s = divmod(max(0.0, t), 60)
    return f"{int(m)}:{s:04.1f}"


def image_stats(im: Image.Image) -> dict:
    a = np.asarray(im.convert("RGB"))
    hsv = cv2.cvtColor(a, cv2.COLOR_RGB2HSV)
    gray = cv2.cvtColor(a, cv2.COLOR_RGB2GRAY)
    return {"brightness": round(float(gray.mean()), 1),
            "saturation": round(float(hsv[..., 1].mean()), 1),
            "sharpness": round(float(cv2.Laplacian(gray, cv2.CV_64F).var()), 1)}
