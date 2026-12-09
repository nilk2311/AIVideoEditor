"""Analyse reference (style sample) videos → .cache/analysis/<name>/{analysis.json, summary.md, sheet_*.jpg}

Usage:
    python tools/analyze_video.py preferences/a.mp4 preferences/b.mp4
    python tools/analyze_video.py preferences/            # cả thư mục
Options:
    --whisper-model small|medium|large-v3   (medium/large chính xác hơn cho tiếng Việt, chậm hơn)
    --language vi        --no-transcript    --no-beats    --force
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from aive import CACHE, ROOT
from aive import analysis as A
from aive.sheets import contact_sheets, fmt_ts, grab_frames_cv, image_stats

VIDEO_EXT = {".mp4", ".mov", ".mkv", ".webm", ".m4v", ".avi"}


def collect(paths: list[str]) -> list[Path]:
    out = []
    for p in map(Path, paths):
        if p.is_dir():
            out += sorted(x for x in p.iterdir() if x.suffix.lower() in VIDEO_EXT)
        elif p.exists():
            out.append(p)
        else:
            print(f"Bỏ qua (không tồn tại): {p}")
    return out


def rel(p: Path) -> str:
    try:
        return p.resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return str(p)


def analyze(path: Path, a) -> Path:
    out_dir = CACHE / "analysis" / path.stem
    out_dir.mkdir(parents=True, exist_ok=True)
    fp = A.fingerprint(path)
    if not a.force and A.load_cached(out_dir, "analysis.json", fp):
        print(f"  (dùng kết quả cũ trong cache)")
        return out_dir / "summary.md"

    info = A.media_info(path)
    dur = info["duration"]
    print("  - thống kê khung hình...")
    st = A.frame_stats(path)
    print("  - tách shot...")
    shots = A.detect_shots(path, dur)
    cuts = [s for s, _ in shots[1:]]
    cut_types = [A.classify_cut(st, c) for c in cuts]

    mids = [(s + e) / 2 for s, e in shots]
    print(f"  - {len(shots)} shot, lấy khung hình...")
    thumbs = grab_frames_cv(path, mids, width=360)
    shot_rows = []
    for i, ((s, e), im) in enumerate(zip(shots, thumbs)):
        row = {"i": i, "start": round(s, 3), "end": round(e, 3), "dur": round(e - s, 3),
               "cut_in": cut_types[i - 1] if i else "start", "motion": A.shot_motion(st, s, e)}
        if im is not None:
            row.update(image_stats(im))
        shot_rows.append(row)

    tr = {"available": False, "reason": "bỏ qua (--no-transcript)"}
    if not a.no_transcript:
        print(f"  - transcript (whisper {a.whisper_model})...")
        tr = A.transcribe(path, out_dir, a.whisper_model, a.language)
    bt = {"available": False, "reason": "bỏ qua (--no-beats)"}
    if not a.no_beats:
        print("  - nhạc / beat...")
        bt = A.beats(path, out_dir)
    align = A.beat_alignment(cuts, bt.get("beats", [])) if bt.get("available") else None

    durs = [r["dur"] for r in shot_rows]
    quarters = []
    for q in range(4):
        qa, qb = dur * q / 4, dur * (q + 1) / 4
        qd = [r["dur"] for r in shot_rows if qa <= (r["start"] + r["end"]) / 2 < qb]
        quarters.append(round(sum(qd) / len(qd), 2) if qd else None)
    pacing = {
        "shot_length": A.stats_summary(durs),
        "cuts_per_minute": round(len(cuts) / dur * 60, 1) if dur else 0,
        "avg_shot_by_quarter": quarters,
        "shots_in_first_3s": sum(1 for r in shot_rows if r["start"] < 3),
        "cut_types": {k: cut_types.count(k) for k in set(cut_types)},
        **A.edge_fades(st),
    }
    look = {
        "brightness_mean": round(sum(st["brightness"]) / max(1, len(st["brightness"])), 1),
        "saturation_mean": round(sum(st["saturation"]) / max(1, len(st["saturation"])), 1),
        "motion_median": A.stats_summary([r["motion"] for r in shot_rows]).get("median"),
    }

    sheet_shots = shot_rows
    if len(shot_rows) > a.max_sheet_shots:
        k = len(shot_rows) / a.max_sheet_shots
        sheet_shots = [shot_rows[int(i * k)] for i in range(a.max_sheet_shots)]
    portrait = info["height"] > info["width"]
    sheets = contact_sheets(
        [thumbs[r["i"]] for r in sheet_shots],
        [f"#{r['i']} {fmt_ts(r['start'])} ({r['dur']:.1f}s)" for r in sheet_shots],
        out_dir / "sheet", cols=4 if portrait else 3, rows=3 if portrait else 4,
        thumb_w=300 if portrait else 400, title=f"{path.name} — 1 khung/shot (giữa shot)")

    data = {"source": rel(path), "media": info, "pacing": pacing, "look": look,
            "audio": {"speech_ratio": A.speech_ratio(tr, dur),
                      "bpm": bt.get("bpm"), "beat_alignment": align, "beats_info": bt.get("reason")},
            "shots": shot_rows, "sheets": [rel(p) for p in sheets]}
    A.save_json(out_dir, "analysis.json", data, fp)
    A.save_json(out_dir, "transcript.json", tr, fp)
    if bt.get("available"):
        A.save_json(out_dir, "beats.json", bt, fp)

    # ---- summary.md (what the AI reads)
    L = [f"# Phân tích: {path.name}", "",
         f"- Nguồn: `{rel(path)}`",
         f"- {info['width']}x{info['height']} @{info['fps']:.2f}fps, dài {dur:.2f}s, "
         f"{'có' if info['has_audio'] else 'KHÔNG có'} âm thanh",
         "", "## Nhịp dựng",
         f"- {len(shots)} shot, {pacing['cuts_per_minute']} cắt/phút",
         f"- Độ dài shot: {pacing['shot_length']}",
         f"- Độ dài shot TB theo 4 phần tư video: {quarters}",
         f"- Số shot trong 3 giây đầu (hook): {pacing['shots_in_first_3s']}",
         f"- Kiểu chuyển cảnh (đoán tự động): {pacing['cut_types']}",
         f"- Fade từ đen ở đầu: {pacing['fade_in_from_black']}, fade về đen ở cuối: {pacing['fade_out_to_black']}",
         "", "## Hình ảnh",
         f"- Độ sáng TB {look['brightness_mean']}/255, độ bão hòa TB {look['saturation_mean']}/255, "
         f"chuyển động (median) {look['motion_median']}",
         "", "## Âm thanh",
         f"- Tỉ lệ thời gian có lời nói: {data['audio']['speech_ratio']}",
         f"- BPM: {bt.get('bpm', '—')} {'' if bt.get('available') else '(' + str(bt.get('reason')) + ')'}",
         f"- Cắt theo beat: {align}" if align else "- Cắt theo beat: không đo được",
         "", "## Transcript"]
    if tr.get("available"):
        L.append(f"(ngôn ngữ: {tr['language']}, model {tr['model']})")
        L += [f"- [{fmt_ts(s['start'])}–{fmt_ts(s['end'])}] {s['text']}" for s in tr["segments"]]
    else:
        L.append(f"Không có: {tr.get('reason')}")
    L += ["", "## Bảng shot", "",
          "| # | start | dur | vào bằng | sáng | bão hòa | chuyển động |", "|---|---|---|---|---|---|---|"]
    L += [f"| {r['i']} | {r['start']:.2f} | {r['dur']:.2f} | {r['cut_in']} | {r.get('brightness', '')} | "
          f"{r.get('saturation', '')} | {r['motion']} |" for r in shot_rows]
    L += ["", "## Contact sheets (xem bằng công cụ đọc ảnh)"] + [f"- `{rel(p)}`" for p in sheets]
    if len(sheet_shots) < len(shot_rows):
        L.append(f"(chỉ hiển thị {len(sheet_shots)}/{len(shot_rows)} shot)")
    summary = out_dir / "summary.md"
    summary.write_text("\n".join(L), encoding="utf-8")
    return summary


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("paths", nargs="+")
    ap.add_argument("--whisper-model", default="small")
    ap.add_argument("--language", help="vd vi, en (mặc định tự nhận)")
    ap.add_argument("--no-transcript", action="store_true")
    ap.add_argument("--no-beats", action="store_true")
    ap.add_argument("--max-sheet-shots", type=int, default=96)
    ap.add_argument("--force", action="store_true", help="phân tích lại dù đã có cache")
    a = ap.parse_args()
    files = collect(a.paths)
    if not files:
        sys.exit("Không có video nào để phân tích")
    for f in files:
        print(f"Phân tích {f} ...")
        print(f"  => {rel(analyze(f, a))}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    main()
