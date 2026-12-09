# AI Video Editor (workspace)

Workspace edit video điều khiển bằng AI agent (Claude Code, Codex, Antigravity, Gemini CLI...).
Bạn ra lệnh bằng lời; AI dùng các script trong `tools/` để phân tích, dựng và render video bằng FFmpeg.

## Cài đặt (một lần)

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
```

FFmpeg: script tự dùng bản FFmpeg đi kèm `imageio-ffmpeg`. Muốn dùng bản đầy đủ (có `ffprobe`) thì cài:
`winget install Gyan.FFmpeg`.

## Cách dùng

1. Bỏ video mẫu vào `preferences/`, video raw vào `RawVideos/`, nhạc vào `Music/` (tùy chọn).
2. Mở thư mục này bằng tool AI rồi ra lệnh:

**Bước 1: tạo template**
> Phân tích các video mẫu a.mp4, b.mp4 trong preferences để tạo template VlogNhanh

(Claude Code: `/tao-template preferences/a.mp4 preferences/b.mp4 VlogNhanh`)

**Bước 2: dựng video**
> Dùng template VlogNhanh với các video RawVideos/x.mp4, y.mp4 để dựng video khoảng 30 giây

(Claude Code: `/edit-video VlogNhanh RawVideos/x.mp4 RawVideos/y.mp4`)

**Bước 3: chỉnh sửa**
> Cắt intro ngắn lại 1 giây, đổi phụ đề sang màu vàng, nhạc nhỏ lại

(Claude Code: `/chinh-sua ...`). Editor thủ công đang được phát triển (`editor/`).

## Cấu trúc

| | |
|---|---|
| `AGENTS.md` | Hướng dẫn cho AI (Claude Code đọc qua `CLAUDE.md`, Gemini qua `GEMINI.md`) |
| `workflows/` | Quy trình chi tiết từng bước |
| `docs/timeline-format.md` | Định dạng `project.json` |
| `VideoEditTemplates/_FORMAT.md` | Định dạng template |
| `tools/` | `analyze_video.py`, `index_raw.py`, `timeline.py`, `captions.py`, `render.py`, `frames.py` |

## Tự chạy script (không qua AI)

```powershell
.venv\Scripts\python tools\timeline.py demo init --aspect 9:16
.venv\Scripts\python tools\timeline.py demo add-clip --source RawVideos\a.mp4 --in 2 --out 5
.venv\Scripts\python tools\timeline.py demo show
.venv\Scripts\python tools\render.py demo --preview
```
