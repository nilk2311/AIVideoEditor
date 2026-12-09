# AI Video Editor — hướng dẫn cho AI agent

Đây là workspace edit video bằng AI. Bạn (AI agent: Claude Code, Codex, Antigravity, Gemini CLI...)
là "bộ não"; các script trong `tools/` là "tay chân". Người dùng ra lệnh bằng tiếng Việt.

## Cấu trúc thư mục

| Thư mục | Nội dung |
|---|---|
| `preferences/` | Video mẫu (biểu mẫu) dùng để phân tích phong cách |
| `VideoEditTemplates/` | Template phong cách: `<Tên template>.md` (định dạng: `VideoEditTemplates/_FORMAT.md`) |
| `RawVideos/` | Video nguyên liệu thô |
| `Music/` | Nhạc nền, SFX (tùy chọn) |
| `Assets/` | Ảnh, sticker, logo, ảnh chụp màn hình để làm overlay (tùy chọn) |
| `projects/<tên>/project.json` | Timeline của một sản phẩm — **nguồn dữ liệu duy nhất** (định dạng: `docs/timeline-format.md`) |
| `output/` | Video đã render |
| `.cache/` | Kết quả phân tích (khung hình, contact sheet, transcript). Có thể xóa, sẽ tự tạo lại |
| `tools/` | Script Python |
| `workflows/` | Quy trình chi tiết cho từng loại yêu cầu — **đọc trước khi làm** |
| `editor/` | Editor thủ công chạy local (đang phát triển) |

## Chạy script

Luôn dùng Python trong virtualenv:

- Windows: `.venv\Scripts\python tools\<script>.py ...`
- Bash trên Windows: `.venv/Scripts/python tools/<script>.py ...`

| Script | Việc |
|---|---|
| `tools/analyze_video.py <video...>` | Phân tích video mẫu: cắt cảnh, nhịp, beat, transcript, contact sheet → `.cache/analysis/<tên>/` |
| `tools/index_raw.py <video hoặc thư mục...>` | Đánh chỉ mục video raw: shot, độ nét, độ sáng, transcript, contact sheet → `.cache/raw_index/<tên>/` |
| `tools/timeline.py <project> <lệnh>` | Tạo / xem / sửa timeline (`init`, `show`, `validate`, `add-clip`, `add-overlay`, `trim`, `split`, `move`, `set`, `remove`, `add-text`, `add-audio`...). Chạy `--help` để xem đủ |
| `tools/captions.py <project> [--words 4]` | Tự tạo phụ đề từ transcript của các clip trên timeline |
| `tools/timeline.py <project> undo` / `history` / `restore N` | Hoàn tác, xem lịch sử, khôi phục revision cũ |
| `tools/render.py <project> [--preview]` | Render `project.json` → `output/<project>.mp4` (`--preview` = nhanh, độ phân giải thấp) |
| `tools/frames.py <video> --at 1.5 3.2 ...` | Trích khung hình tại các thời điểm để xem kỹ |
| `tools/check_faces.py <project>` | Kiểm tra overlay / chữ có che mặt người nói không (dùng `.cache/raw_index/<raw>/faces.json`) |

## Quy trình theo loại yêu cầu

- **"Phân tích video mẫu ... tạo template ..."** → làm theo `workflows/tao-template.md`
- **"Dùng template ... edit video raw ..."** → làm theo `workflows/edit-video.md`
- **Yêu cầu sửa video đang làm** ("cắt ngắn đoạn intro", "thêm chữ ở giây 5", "đổi chuyển cảnh"...) → làm theo `workflows/chinh-sua.md`

## Quy tắc bắt buộc

1. **Không sửa, xóa, ghi đè** file trong `preferences/` và `RawVideos/`. Chỉ đọc.
2. **Sửa timeline qua `tools/timeline.py`**, hạn chế sửa tay `project.json`. Nếu buộc phải sửa tay: giữ đúng schema, tăng `revision` lên 1, rồi chạy `timeline.py <project> validate`.
3. Người dùng có thể đang mở Editor và sửa cùng lúc. Trước mỗi đợt sửa hãy chạy `timeline.py <project> show` để thấy trạng thái mới nhất, đừng dựa vào trí nhớ.
4. **Tiết kiệm token khi xem hình**: xem contact sheet (`sheet_*.jpg`) trước; chỉ trích khung hình riêng lẻ (`tools/frames.py`) khi cần xem kỹ.
5. Mọi thời gian tính bằng **giây** (số thực). `in`/`out` là thời gian trong file nguồn; `start`/`end` của text/audio là thời gian trên timeline thành phẩm.
6. Sau khi dựng hoặc sửa xong, render `--preview` để kiểm tra lỗi, báo cho người dùng đường dẫn file output và tóm tắt những gì đã làm.
7. Nếu script lỗi vì thiếu thư viện hoặc FFmpeg, báo cho người dùng, đừng tự cài phần mềm hệ thống.
8. **Luật cứng: không bao giờ che mặt người đang nói** bằng overlay, sticker hay chữ. `check_faces.py` phải báo OK trước khi render bản cuối.
9. **Raw thiếu cảnh cho kịch bản → dừng lại đề xuất quay bổ sung** (danh sách cảnh + lời thoại) trước khi dựng, trừ khi người dùng bảo cứ dựng (chi tiết: `workflows/edit-video.md` bước 4b).
