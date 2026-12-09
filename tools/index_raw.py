"""Index raw footage → .cache/raw_index/<name>/{index.json, summary.md, sheet_*.jpg}
and an overview of all indexed videos at .cache/raw_index/_overview.md

Each shot is split into segments of at most --segment-max seconds; every segment gets a thumbnail
(on the contact sheets, labelled with its source time range) and quality stats, so the AI can pick
`in`/`out` points without watching the whole video.

Usage:
    python tools/index_raw.py RawVideos/                 # cả thư mục
    python tools/index_raw.py RawVideos/a.mp4 --language vi
"""
from __future__ import annotations

import argparse
import json
import statistics
import sys

from aive import CACHE
from aive import analysis as A
from aive.sheets import contact_sheets, fmt_ts, grab_frames_cv, image_stats
from analyze_video import collect, rel


def index(path, a) -> dict:
    out_dir = CACHE / "raw_index" / path.stem
    out_dir.mkdir(parents=True, exist_ok=True)
    fp = A.fingerprint(path)
    if not a.force and (cached := A.load_cached(out_dir, "index.json", fp)):
        print("  (dùng kết quả cũ trong cache)")
        return cached

    info = A.media_info(path)
    dur = info["duration"]
    print("  - thống kê khung hình...")
    st = A.frame_stats(path, max_rate=10)
    print("  - tách shot...")
    shots = A.detect_shots(path, dur)
    segs = []
    for si, (s, e) in enumerate(shots):
        n = max(1, round((e - s) / a.segment_max + 0.49))
        step = (e - s) / n
        for k in range(n):
            segs.append({"shot": si, "start": round(s + k * step, 2), "end": round(s + (k + 1) * step, 2)})
    print(f"  - {len(shots)} shot / {len(segs)} đoạn, lấy khung hình...")
    thumbs = grab_frames_cv(path, [(g["start"] + g["end"]) / 2 for g in segs], width=360)
    tr = {"available": False, "reason": "bỏ qua (--no-transcript)"}
    if not a.no_transcript:
        print(f"  - transcript (whisper {a.whisper_model})...")
        tr = A.transcribe(path, out_dir, a.whisper_model, a.language)

    for i, (g, im) in enumerate(zip(segs, thumbs)):
        g["id"] = f"{path.stem}#{i}"
        g["motion"] = A.shot_motion(st, g["start"], g["end"])
        if im is not None:
            g.update(image_stats(im))
        g["speech"] = A.text_in(tr, g["start"], g["end"])
    sharp_med = statistics.median([g.get("sharpness", 0) for g in segs]) or 1
    motion_med = statistics.median([g["motion"] for g in segs]) or 0.01
    for g in segs:
        flags = []
        if g.get("brightness", 255) < 40:
            flags.append("tối")
        if g.get("sharpness", sharp_med) < 0.35 * sharp_med:
            flags.append("mờ")
        if g["motion"] > max(3 * motion_med, 8):
            flags.append("rung/chuyển động mạnh")
        if g["end"] - g["start"] < 0.6:
            flags.append("ngắn")
        g["flags"] = flags

    portrait = info["height"] > info["width"]
    sheets = contact_sheets(
        thumbs, [f"#{i} {fmt_ts(g['start'])}-{fmt_ts(g['end'])}" for i, g in enumerate(segs)],
        out_dir / "sheet", cols=4 if portrait else 3, rows=3 if portrait else 4,
        thumb_w=300 if portrait else 400, title=f"{path.name} — nguồn: {rel(path)}")
    data = {"source": rel(path), "media": info, "shots": len(shots), "segments": segs,
            "speech_ratio": A.speech_ratio(tr, dur), "sheets": [rel(p) for p in sheets]}
    A.save_json(out_dir, "index.json", data, fp)
    A.save_json(out_dir, "transcript.json", tr, fp)

    L = [f"# Video raw: {path.name}", "",
         f"- Nguồn (dùng trong timeline): `{rel(path)}`",
         f"- {info['width']}x{info['height']} @{info['fps']:.2f}fps, dài {dur:.2f}s, "
         f"{'có' if info['has_audio'] else 'không có'} âm thanh, lời nói chiếm {data['speech_ratio']:.0%}",
         f"- {len(shots)} shot, {len(segs)} đoạn (≤{a.segment_max}s)",
         "", "| # | in | out | sáng | nét | chuyển động | cảnh báo | lời nói |", "|---|---|---|---|---|---|---|---|"]
    L += [f"| {i} | {g['start']:.2f} | {g['end']:.2f} | {g.get('brightness', '')} | {g.get('sharpness', '')} | "
          f"{g['motion']} | {', '.join(g['flags'])} | {g['speech'][:80]} |" for i, g in enumerate(segs)]
    L += ["", "## Contact sheets"] + [f"- `{rel(p)}`" for p in sheets]
    if tr.get("available"):
        L += ["", f"## Transcript ({tr['language']})"]
        L += [f"- [{s['start']:.2f}–{s['end']:.2f}] {s['text']}" for s in tr["segments"]]
    L += ["", "## Ghi chú nội dung (AI điền sau khi xem contact sheet)", "",
          "<!-- Mô tả ngắn từng đoạn: #i: nội dung, góc máy, có dùng được cho hook/CTA... -->"]
    notes = out_dir / "notes.md"
    if not notes.exists():
        notes.write_text(f"# Ghi chú nội dung: {path.name}\n\n", encoding="utf-8")
    (out_dir / "summary.md").write_text("\n".join(L), encoding="utf-8")
    return data


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("paths", nargs="+")
    ap.add_argument("--segment-max", type=float, default=4.0, help="độ dài tối đa mỗi đoạn (giây)")
    ap.add_argument("--whisper-model", default="small")
    ap.add_argument("--language")
    ap.add_argument("--no-transcript", action="store_true")
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    files = collect(a.paths)
    if not files:
        sys.exit("Không có video nào")
    for f in files:
        print(f"Đánh chỉ mục {f} ...")
        index(f, a)

    root = CACHE / "raw_index"
    rows = ["# Tổng quan video raw đã đánh chỉ mục", "",
            "| video | nguồn | thời lượng | khung | đoạn | lời nói | summary | ghi chú AI |",
            "|---|---|---|---|---|---|---|---|"]
    for d in sorted(p for p in root.iterdir() if (p / "index.json").exists()):
        x = json.loads((d / "index.json").read_text(encoding="utf-8"))
        m = x["media"]
        rows.append(f"| {d.name} | `{x['source']}` | {m['duration']:.1f}s | {m['width']}x{m['height']} | "
                    f"{len(x['segments'])} | {x['speech_ratio']:.0%} | `{rel(d / 'summary.md')}` | "
                    f"`{rel(d / 'notes.md')}` |")
    (root / "_overview.md").write_text("\n".join(rows), encoding="utf-8")
    print(f"=> {rel(root / '_overview.md')}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    main()
