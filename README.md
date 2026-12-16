# AI Video Editor

Workspace dựng video bằng lời nói, do AI agent điều khiển (Claude Code, Codex, Antigravity, Gemini CLI...).

Bạn đưa vài **video mẫu** có phong cách mình thích và một mớ **video quay thô**, rồi ra lệnh bằng tiếng Việt.
AI sẽ học phong cách từ video mẫu, chọn cảnh hay từ video thô, dựng timeline, thêm phụ đề, chữ nhấn,
ảnh minh họa, nhạc nền và render ra file MP4 bằng FFmpeg.

AI là "bộ não", các script Python trong `tools/` là "tay chân". Mọi thứ chạy trên máy bạn.

## Tính năng

- **Học phong cách từ video mẫu**: phát hiện cắt cảnh, đo nhịp dựng, beat nhạc, lời thoại (transcript),
  bố cục chữ, rồi ghi thành một **template** tái sử dụng được (`VideoEditTemplates/`).
- **Đánh chỉ mục video thô**: tách shot, chấm độ nét / độ sáng, nhận dạng giọng nói, tìm vị trí khuôn mặt,
  tạo contact sheet để AI xem nhanh mà không tốn token.
- **Dựng video theo template**: chọn và sắp xếp cảnh, cắt bỏ khoảng lặng, chuyển cảnh, phụ đề tự động,
  overlay (chia khung, sticker, ảnh chụp màn hình), nhạc nền, chỉnh màu.
- **Chỉnh sửa bằng lời**: "cắt intro ngắn lại 1 giây", "phụ đề màu vàng", "nhạc nhỏ lại"... có `undo`,
  lịch sử và khôi phục revision cũ.
- **Không che mặt người nói**: `check_faces.py` kiểm tra chữ và overlay trước khi render bản cuối.
- **Báo thiếu cảnh**: nếu video thô không đủ cho kịch bản, AI dừng lại và đề xuất danh sách cảnh cần quay bổ sung.

## Cách hoạt động

```
preferences/ (video mẫu) ──analyze_video──▶ VideoEditTemplates/<Tên>.md  (template phong cách)
                                                       │
RawVideos/ (video thô) ────index_raw──────▶ .cache/    │
                                              │        ▼
                                              └──▶ projects/<tên>/project.json  (timeline)
                                                       │   ▲
                                                       │   └── chỉnh sửa: timeline.py / captions.py
                                                       ▼
                                              render.py ──▶ output/<tên>.mp4
```

`project.json` là nguồn dữ liệu duy nhất của mỗi video. AI, script và Editor thủ công (sắp có)
đều đọc và ghi cùng file này. Định dạng: [`docs/timeline-format.md`](docs/timeline-format.md).

## Yêu cầu

- Windows (đã dùng trên Windows 10). Các script là Python thuần nên có thể chạy được trên macOS/Linux.
- Python 3 (đã thử với 3.13).
- FFmpeg: script tự dùng bản đi kèm `imageio-ffmpeg`. Nên cài bản đầy đủ (có `ffprobe`):
  `winget install Gyan.FFmpeg`.
- Một AI agent đọc được thư mục này: Claude Code, Codex, Gemini CLI, Antigravity...

## Cài đặt

```powershell
git clone https://github.com/nilk2311/AIVideoEditor.git
cd AIVideoEditor
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
```

`faster-whisper` (nhận dạng giọng nói) và `librosa` (bắt beat) là tùy chọn nhưng nên cài.
Lần đầu chạy, `faster-whisper` sẽ tải model về máy.

## Cách dùng

1. Bỏ video mẫu vào `preferences/`, video thô vào `RawVideos/`. Nhạc vào `Music/`, ảnh/logo/sticker vào `Assets/` (tùy chọn).
2. Mở thư mục này bằng AI agent và ra lệnh.

**Bước 1: tạo template từ video mẫu**

> Phân tích các video mẫu a.mp4, b.mp4 trong preferences để tạo template VlogNhanh

Claude Code: `/tao-template preferences/a.mp4 preferences/b.mp4 VlogNhanh`

**Bước 2: dựng video từ video thô**

> Dùng template VlogNhanh với các video RawVideos/x.mp4, y.mp4 để dựng video khoảng 30 giây

Claude Code: `/edit-video VlogNhanh RawVideos/x.mp4 RawVideos/y.mp4`

**Bước 3: chỉnh sửa**

> Cắt intro ngắn lại 1 giây, đổi phụ đề sang màu vàng, nhạc nhỏ lại

Claude Code: `/chinh-sua ...`

Video thành phẩm nằm trong `output/`.

## Template có sẵn

| Template | Mô tả |
|---|---|
| [`GioiThieuSanPham`](VideoEditTemplates/GioiThieuSanPham.md) | Video dọc 9:16, ~75-100 giây, một người nói thẳng vào camera giới thiệu sản phẩm / công cụ AI, xen B-roll, hook chữ to, kết bằng CTA |

Tự tạo template mới bằng Bước 1. Định dạng template: [`VideoEditTemplates/_FORMAT.md`](VideoEditTemplates/_FORMAT.md).

## Tự chạy script (không qua AI)

```powershell
.venv\Scripts\python tools\timeline.py demo init --aspect 9:16
.venv\Scripts\python tools\timeline.py demo add-clip --source RawVideos\a.mp4 --in 2 --out 5
.venv\Scripts\python tools\timeline.py demo add-text --text "Xin chào" --start 0 --end 2
.venv\Scripts\python tools\timeline.py demo show
.venv\Scripts\python tools\render.py demo --preview
```

| Script | Việc |
|---|---|
| `tools/analyze_video.py` | Phân tích video mẫu: cắt cảnh, nhịp, beat, transcript, contact sheet |
| `tools/index_raw.py` | Đánh chỉ mục video thô: shot, độ nét, độ sáng, transcript, khuôn mặt |
| `tools/timeline.py` | Tạo / xem / sửa timeline (`init`, `add-clip`, `add-text`, `add-overlay`, `trim`, `split`, `set`, `undo`...). Chạy `--help` để xem đủ |
| `tools/captions.py` | Tự tạo phụ đề từ transcript |
| `tools/render.py` | Render `project.json` ra MP4 (`--preview` = nhanh, độ phân giải thấp) |
| `tools/frames.py` | Trích khung hình tại các thời điểm |
| `tools/check_faces.py` | Kiểm tra chữ / overlay có che mặt người nói không |

## Cấu trúc thư mục

| Thư mục / file | Nội dung |
|---|---|
| `AGENTS.md` | Hướng dẫn cho AI agent (Claude Code đọc qua `CLAUDE.md`, Gemini qua `GEMINI.md`) |
| `workflows/` | Quy trình chi tiết: tạo template, dựng video, chỉnh sửa |
| `.claude/skills/` | Lệnh tắt cho Claude Code: `/tao-template`, `/edit-video`, `/chinh-sua` |
| `VideoEditTemplates/` | Template phong cách |
| `projects/` | Timeline của từng sản phẩm (`project.json` + lịch sử `.history/`) |
| `docs/` | Tài liệu định dạng timeline |
| `tools/` | Script Python |
| `editor/` | Editor thủ công chạy local (đang phát triển) |
| `preferences/`, `RawVideos/`, `Music/`, `Assets/` | Media của bạn, không đưa lên git |
| `output/`, `.cache/` | Video đã render và kết quả phân tích, không đưa lên git |

## Lộ trình

- [x] Phân tích video mẫu, tạo template
- [x] Dựng và render video theo template, phụ đề tự động, overlay, kiểm tra che mặt
- [x] Chỉnh sửa bằng lời, undo / lịch sử
- [ ] Editor thủ công trên web: xem trước timeline, kéo thả, trim, tự cập nhật khi AI sửa ([`editor/README.md`](editor/README.md))
