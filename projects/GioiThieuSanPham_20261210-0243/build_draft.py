"""Build the draft timeline for rawtest01 with template GioiThieuSanPham."""
import json
import sys
import time
from pathlib import Path

ROOT = Path(r"E:\Claude\AIVideoEditor")
sys.path.insert(0, str(ROOT / "tools"))
from aive import model as M  # noqa: E402

SRC = "RawVideos/rawtest01.mp4"
name = sys.argv[1]

# (in, out, zoom, note) — source seconds, cut at word boundaries (Whisper medium)
CUTS = [
    (0.45, 4.55, 1.0, "hook"),        # Các bạn có biết để tạo ra một dòng sản phẩm dầu gội bơ LAEM,
    (4.55, 6.95, 1.0, "hook"),       # chúng tôi đã bắt đầu từ đâu không?
    (8.10, 11.26, 1.0, "context"),    # Chúng tôi đã cùng đội ngũ R&D nghiên cứu từng thành phần
    (11.26, 15.15, 1.12, "context"),  # Từ bơ hỗ trợ làm mềm tóc, argan giúp giảm khô xơ
    (29.92, 33.12, 1.0, "context"),   # Mái tóc của người Việt Nam với môi trường và với khí hậu
    (33.12, 36.55, 1.12, "context"),  # Đấy chính là một bài toán mà chúng tôi đã giải được đấy ạ
    (38.36, 42.25, 1.0, "steps"),     # Và sau khi nghiên cứu được một dòng sản phẩm dầu gội bơ
    (42.90, 47.24, 1.12, "steps"),    # thì công đoạn cuối cùng là làm thế nào để chúng tôi có thể
    (49.10, 52.45, 1.0, "steps"),     # kiểm soát được chất lượng hàng cũng như là cùng với nhà máy
    (52.45, 56.45, 1.12, "steps"),    # để làm sao đưa ra được một sản phẩm tốt nhất đến người tiêu dùng
    (58.72, 62.80, 1.0, "twist"),     # Với LAEM, chúng tôi rất trân trọng sự hỗ trợ vô cùng nhiệt tình,
    (63.18, 67.48, 1.12, "twist"),    # vô cùng tâm huyết đến từ tập đoàn nhà máy Thái Hương cùng đội ngũ R&D
    (67.48, 72.52, 1.0, "twist"),     # đã cùng với LAEM để ra một sản phẩm vô cùng tuyệt vời, ... chất lượng
    (72.52, 76.08, 1.12, "cta"),      # Để chúng ta một lần nữa khẳng định thêm về dòng mỹ phẩm Việt Nam
    (76.08, 79.04, 1.0, "cta"),       # về những sản phẩm Việt mang ra thị trường
    (79.04, 82.06, 1.12, "cta"),      # Và thậm chí còn hơn thế nữa, sản phẩm của LAEM
    (82.06, 86.98, 1.0, "cta"),       # sẽ một ngày được vươn ra thị trường quốc tế ... nhà máy Thái Hương
    (88.30, 90.62, 1.0, "cta"),       # logo LAEM + "Cảm ơn các bạn đã theo dõi"
]

video = []
for i, (a, b, z, note) in enumerate(CUTS):
    video.append({"id": f"v{i + 1}", "source": SRC, "in": a, "out": b, "speed": 1.0, "volume": 1.0,
                  "fit": "cover", "zoom": 1.08 if z > 1 else 1.0, "anchor": "bottom" if z > 1 else "center",
                  "transition": {"type": "hblur", "duration": 0.25} if i == len(CUTS) - 1 else None,
                  "color": None, "note": note})

proj = M.new_project(name, 1080, 1920, 30, "GioiThieuSanPham")
proj["video"] = video
proj["settings"]["color"].update(brightness=0.02, contrast=1.03, saturation=1.0)
ACCENT = "#A8E063"  # xanh lá bơ, hợp bao bì sản phẩm
proj["styles"] = {
    "caption": {"font": "Arial", "bold": True, "size": 54, "color": "white", "border_color": "black",
                "border_width": 3, "box": False, "box_color": "black@0.5", "box_padding": 16,
                "position": "bottom", "margin": 0.33, "max_chars_per_line": 27, "uppercase": False,
                "animation": "none"},
    "hook": {"font": "Arial", "bold": True, "size": 104, "color": "white", "border_color": "black",
             "border_width": 4, "box": False, "box_color": "black@0.5", "box_padding": 16, "position": "top",
             "margin": 0.13, "max_chars_per_line": 14, "uppercase": False, "animation": "fade"},
    "keyword": {"font": "Arial", "bold": True, "size": 72, "color": ACCENT, "border_color": "black",
                "border_width": 4, "box": False, "box_color": "black@0.5", "box_padding": 16, "position": "top",
                "margin": 0.085, "max_chars_per_line": 22, "uppercase": False, "animation": "fade"},
    "cta": {"font": "Arial", "bold": True, "size": 70, "color": "white", "border_color": "black",
            "border_width": 4, "box": True, "box_color": "black@0.45", "box_padding": 20, "position": "bottom",
            "margin": 0.16, "max_chars_per_line": 20, "uppercase": False, "animation": "fade"},
}
M.normalize(proj)
rows, total = M.layout(proj)


def tl(src_t: float) -> float:
    """source time → output timeline time (first clip containing it)."""
    for r in rows:
        c = r["clip"]
        if c["in"] - 0.01 <= src_t <= c["out"] + 0.01:
            return round(r["start"] + (src_t - c["in"]), 2)
    raise ValueError(src_t)


ov = []


def overlay(src, start, end, preset, **kw):
    presets = {
        "top-half": {"x": 0.5, "y": 0.25, "w": 1.0, "h": 0.5, "fit": "cover"},
        "screenshot": {"x": 0.5, "y": 0.27, "w": 0.86, "h": None, "radius": 24,
                       "border": {"width": 6, "color": "white"}, "animation": "slide-down"},
        "sticker": {"x": 0.5, "y": 0.3, "w": 0.32, "h": None, "animation": "slide-up"},
        "top-illus": {"x": 0.5, "y": 0.19, "w": 1.0, "h": 0.38, "fit": "cover", "animation": "slide-down",
                      "anim_duration": 0.35, "push": 0.2},
    }
    o = {**M.OVERLAY_DEFAULTS, **presets[preset], **kw, "id": f"o{len(ov) + 1}", "source": src,
         "start": start, "end": end}
    ov.append(o)


# Minh họa chỉ cho đoạn thoại diễn giải thông tin cụ thể (không cho câu hỏi hook).
# Đoạn thoại 2 (nguồn 8.2-15.12): "Chúng tôi đã cùng đội ngũ R&D nghiên cứu ... argan giúp giảm khô xơ"
# → khung minh họa phía trên (0.38 chiều cao), vào sau 1s, ở tới hết đoạn thoại; video chính bị đẩy xuống.
overlay("Assets/broll_rd_laem.mp4", tl(8.2) + 1.0, tl(15.12), "top-illus",
        **{"note": "minh họa đoạn thoại 2: R&D + sản phẩm (ghép từ B-roll 37.15-37.95, 57.2-57.85)"})
# twist: logo khi nói "Với LAEM"
overlay("Assets/laem_logo.png", tl(58.9), tl(61.6), "sticker",
        **{"w": 0.26, "x": 0.8, "y": 0.135, "rotate": -8, "note": "logo LAEM"})
# cta: logo khi nói "sản phẩm của LAEM ... thị trường quốc tế"
overlay("Assets/laem_logo.png", tl(80.8), tl(82.06), "sticker",
        **{"w": 0.26, "x": 0.8, "y": 0.135, "rotate": -8, "note": "logo LAEM"})
proj["overlay"] = ov

texts = []


def text(t, start, end, style, **override):
    texts.append({"id": f"t{len(texts) + 1}", "text": t, "start": round(start, 2), "end": round(end, 2),
                  "style": style, "override": override})


# hook title: nằm gọn trong khoảng trống phía trên mũ (mặt bắt đầu ở ~0.18 chiều cao)
text("Dầu gội bơ LAEM\nbắt đầu từ đâu?", 0.3, tl(6.95) - 0.05, "hook", margin=0.06, size=80, max_chars_per_line=18)
text("Bơ: làm mềm tóc", tl(11.3), tl(13.9), "keyword")
text("Argan: giảm khô xơ", tl(13.9), tl(15.15), "keyword")
text("Hợp tóc & khí hậu Việt Nam", tl(30.0), tl(33.1), "keyword")
text("Bài toán đã được giải", tl(33.5), tl(36.5), "keyword")
text("Kiểm soát chất lượng", tl(49.1), tl(52.4), "keyword")
text("Nhà máy Thái Hương + đội ngũ R&D", tl(63.6), tl(67.4), "keyword")
text("Mỹ phẩm Việt vươn ra quốc tế", tl(82.1), tl(86.9), "keyword")
text("Cảm ơn các bạn đã theo dõi!", tl(89.6), total, "cta")

# Phụ đề: chép lại theo lời nói, sửa lỗi Whisper; (source start, source end, text)
CAPS = [
    (0.62, 2.12, "Các bạn có biết để tạo ra"), (2.12, 3.62, "một dòng sản phẩm dầu gội"),
    (3.62, 4.50, "bơ LAEM,"), (4.60, 5.60, "chúng tôi đã bắt đầu"), (5.60, 6.95, "từ đâu không?"),
    (8.20, 9.38, "Chúng tôi đã cùng đội ngũ"), (9.38, 11.24, "R&D nghiên cứu từng thành phần."),
    (11.28, 12.54, "Từ bơ, hỗ trợ"), (12.54, 13.80, "làm mềm tóc, argan"), (13.92, 15.12, "giúp giảm khô xơ."),
    (29.95, 31.30, "Mái tóc của người Việt Nam"), (31.30, 33.10, "với môi trường và với khí hậu."),
    (33.14, 34.64, "Đấy chính là một bài toán"), (34.64, 36.50, "mà chúng tôi đã giải được đấy ạ."),
    (38.40, 40.00, "Và sau khi nghiên cứu"), (40.00, 42.22, "được một dòng sản phẩm dầu gội bơ,"),
    (42.96, 44.80, "thì công đoạn cuối cùng"), (44.80, 46.44, "đấy chính là làm thế nào"),
    (46.44, 47.22, "để chúng tôi có thể"),
    (49.14, 50.88, "kiểm soát được chất lượng hàng"), (50.88, 52.43, "cũng như là cùng với nhà máy"),
    (52.47, 54.04, "để làm sao đưa ra được"), (54.04, 55.40, "một sản phẩm tốt nhất"),
    (55.40, 56.43, "đến người tiêu dùng."),
    (58.80, 59.96, "Với LAEM, chúng tôi"), (59.96, 61.84, "rất trân trọng sự hỗ trợ"),
    (61.96, 62.78, "vô cùng nhiệt tình,"),
    (63.24, 64.52, "vô cùng tâm huyết đến từ"), (64.52, 66.20, "tập đoàn nhà máy Thái Hương"),
    (66.20, 67.46, "cùng đội ngũ R&D"),
    (67.50, 68.92, "đã cùng với LAEM để đưa ra"), (68.92, 70.26, "một sản phẩm vô cùng tuyệt vời,"),
    (70.26, 71.40, "một sản phẩm vô cùng chất lượng"), (71.40, 72.50, "đến người tiêu dùng."),
    (72.54, 74.20, "Để chúng ta một lần nữa khẳng định"), (74.20, 76.06, "thêm về dòng mỹ phẩm Việt Nam,"),
    (76.10, 77.84, "về những sản phẩm Việt"), (77.84, 79.02, "mang ra thị trường."),
    (79.06, 80.82, "Và thậm chí còn hơn thế nữa,"), (80.82, 82.04, "sản phẩm của LAEM"),
    (82.08, 83.52, "sẽ một ngày được vươn ra"), (83.52, 84.50, "thị trường quốc tế"),
    (84.50, 85.60, "có sự đồng hành đến từ"), (85.60, 86.96, "nhà máy Thái Hương."),
]
for a, b, t in CAPS:
    texts.append({"id": f"t{len(texts) + 1}", "text": t, "start": tl(a), "end": tl(b), "style": "caption",
                  "override": {}, "auto": "manual-caption"})
proj["text"] = texts

out = ROOT / "projects" / name / "draft.json"
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(json.dumps(proj, ensure_ascii=False, indent=2), encoding="utf-8")
print(out, f"total={total:.2f}s", len(video), "clip")
