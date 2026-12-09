# Editor thủ công (chưa làm — giai đoạn tiếp theo)

Web app chạy local (`http://localhost:xxxx`) để xem và chỉnh tay `projects/<tên>/project.json`.

## Yêu cầu chính
- Mở một project, preview video theo timeline (không cần render).
- Timeline nhiều track: video (clip nối tiếp + chuyển cảnh), text, audio.
- Thao tác: kéo đổi thứ tự, kéo mép để trim, tách tại playhead, xóa, sửa thuộc tính (speed, volume, zoom, fit, chuyển cảnh, chữ, style).
- **Tự tải lại khi `project.json` đổi** (AI sửa qua `tools/timeline.py`): theo dõi file, đẩy cập nhật qua WebSocket.
- Ghi file theo cùng cơ chế `revision` (từ chối ghi nếu revision trên đĩa đã khác) và lưu `.history/` để `undo` dùng chung với CLI.
- Nút "Render" gọi `tools/render.py` (preview / bản cuối).

## Hướng kỹ thuật dự kiến
- Backend nhỏ (Python FastAPI hoặc Node) để: đọc/ghi project.json, theo dõi file, phục vụ file video nguồn (hỗ trợ HTTP Range), gọi render.
- Frontend React; preview bằng `<video>` nhảy theo clip, hoặc Remotion Player để preview cả chuyển cảnh và chữ.
- Tính toán thời gian dùng đúng quy tắc trong `docs/timeline-format.md` (độ dài snap theo frame, chuyển cảnh chồng lấn).
