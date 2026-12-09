"""Auto-generate captions (phụ đề) from the transcripts of the clips on the timeline.

If the timeline has audio items with "role": "voice", captions come from those (voice-over / A-roll
speech kept continuous under B-roll cutaways); otherwise from the clips with volume > 0.

Requires the sources to be indexed first (index_raw.py, with transcript). Existing auto captions
(text items with "auto": "caption") are replaced; hand-made text items are kept.

Usage:
    python tools/captions.py <project> [--words 4] [--style caption] [--min-gap 0.4]
    python tools/captions.py <project> --clear      # xóa phụ đề tự động
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

from aive import CACHE
from aive import model as M


def load_words(source: str) -> list[dict] | None:
    f = CACHE / "raw_index" / Path(source).stem / "transcript.json"
    if not f.exists():
        f = CACHE / "analysis" / Path(source).stem / "transcript.json"
    if not f.exists():
        return None
    tr = json.loads(f.read_text(encoding="utf-8"))
    if not tr.get("available"):
        return []
    return [w for s in tr["segments"] for w in s.get("words", []) if w["w"]]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("project")
    ap.add_argument("--words", type=int, default=4, help="số từ tối đa mỗi câu phụ đề")
    ap.add_argument("--style", default="caption")
    ap.add_argument("--min-gap", type=float, default=0.4, help="ngắt câu khi im lặng lâu hơn (giây)")
    ap.add_argument("--clear", action="store_true")
    a = ap.parse_args()

    path = M.project_path(a.project)
    proj = M.normalize(M.load(path))
    rev = proj["revision"]
    proj["text"] = [t for t in proj["text"] if t.get("auto") != "caption"]
    added, missing = 0, set()
    if not a.clear:
        rows, total = M.layout(proj)
        # spans of speech on the timeline: (source, src_in, src_out, speed, tl_start, visible_from, tl_end)
        voice = [x for x in proj["audio"] if x.get("role") == "voice"]
        spans = []
        if voice:  # a dedicated voice track exists → captions come from it, not from the clips
            for v in voice:
                end = float(v["end"]) if v.get("end") is not None else total
                vin = float(v.get("in", 0))
                spans.append((v["source"], vin, vin + end - float(v["start"]), 1.0, float(v["start"]),
                              float(v["start"]), end))
        else:
            for r in rows:
                c = r["clip"]
                if float(c.get("volume", 1)) > 0:
                    spans.append((c["source"], float(c["in"]), float(c["out"]), float(c.get("speed", 1)),
                                  r["start"], r["start"] + r["overlap"], r["end"]))
        for source, cin, cout, sp, tl_start, vis_a, tl_end in spans:
            words = load_words(source)
            if words is None:
                missing.add(source)
                continue
            ws = []
            for w in words:
                if w["s"] >= cin and w["e"] <= cout + 0.05:
                    ts = tl_start + (w["s"] - cin) / sp
                    te = tl_start + (min(w["e"], cout) - cin) / sp
                    if ts >= vis_a - 0.05:
                        ws.append({"w": w["w"], "s": ts, "e": te})
            chunk: list[dict] = []

            def flush():
                nonlocal added, chunk
                if chunk:
                    proj["text"].append({
                        "id": M._next_id(proj["text"], "t"), "text": " ".join(x["w"] for x in chunk),
                        "start": round(chunk[0]["s"], 3), "end": round(min(chunk[-1]["e"] + 0.15, tl_end), 3),
                        "style": a.style, "override": {}, "auto": "caption"})
                    added += 1
                chunk = []

            for w in ws:
                if chunk and (len(chunk) >= a.words or w["s"] - chunk[-1]["e"] > a.min_gap):
                    flush()
                chunk.append(w)
                if re.search(r"[.!?,;:…]$", w["w"]):
                    flush()
            flush()
        # make consecutive captions not overlap
        caps = sorted((t for t in proj["text"] if t.get("auto") == "caption"), key=lambda t: t["start"])
        for x, y in zip(caps, caps[1:]):
            if x["end"] > y["start"]:
                x["end"] = round(y["start"], 3)
    errors, _ = M.validate(proj)
    if errors:
        sys.exit("Không lưu, timeline lỗi:\n" + "\n".join(errors))
    M.save(path, proj, expect_revision=rev)
    print(f"{'Đã xóa phụ đề tự động' if a.clear else f'Thêm {added} câu phụ đề'} | revision {proj['revision']}")
    for m in sorted(missing):
        print(f"cảnh báo: chưa có transcript cho {m} — chạy index_raw.py trước")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    main()
