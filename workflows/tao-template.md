# Quy trình: Phân tích video mẫu → tạo Template

**Đầu vào:** danh sách video mẫu (thường trong `preferences/`), tên template.
**Đầu ra:** `VideoEditTemplates/<TênTemplate>.md` đúng định dạng `VideoEditTemplates/_FORMAT.md`.

Nếu người dùng chưa nói tên template, tự đặt tên ngắn gọn (không dấu, không khoảng trắng) theo phong cách và báo lại.

## Các bước

1. **Đọc định dạng**: `VideoEditTemplates/_FORMAT.md`.
2. **Đo đạc bằng script** (chạy một lần cho tất cả video mẫu):
   ```
   .venv\Scripts\python tools\analyze_video.py preferences\X.mp4 preferences\Y.mp4 --language vi
   ```
   Bỏ `--language` nếu video không phải tiếng Việt. Thêm `--whisper-model medium` nếu transcript kém.
   Lần chạy đầu sẽ tải model Whisper (vài trăm MB).
3. **Đọc số liệu**: `.cache/analysis/<tên>/summary.md` của từng video.
4. **Xem hình**: mở các `sheet_*.jpg` (mỗi ô = 1 shot, có thời điểm và độ dài). Quan sát:
   - loại cảnh (cận / trung / toàn, có người hay không, góc máy), cách mở đầu và kết thúc
   - chữ trên màn hình: vị trí, kích cỡ tương đối, màu, viền / khung nền, chữ hoa, số chữ mỗi dòng
   - màu sắc tổng thể, khung hình (dọc/ngang, có viền mờ không), hiệu ứng zoom
   - Cần xem kỹ một đoạn (vd 3 giây đầu, kiểu chuyển cảnh): `tools\frames.py <video> --at 0.2 0.6 1.0 1.4 --sheet`
5. **Đối chiếu transcript** với thứ tự shot để rút ra **cấu trúc kịch bản**: hook nói gì, thân bài triển khai thế nào, kết/CTA ra sao. Ghi lại các mẫu câu.
6. **Tổng hợp nhiều video**: lấy giá trị đại diện (trung vị) cho số liệu; với điểm khác nhau giữa các video, ghi rõ khoảng giá trị hoặc biến thể trong phần mô tả.
7. **Viết template** `VideoEditTemplates/<TênTemplate>.md`:
   - YAML: điền đủ các khóa như mẫu. Số liệu lấy từ đo đạc, không bịa; thứ không đo được thì ước lượng từ hình và ghi chú "ước lượng".
   - `text.*.style` dùng đúng các khóa style trong `docs/timeline-format.md`; `size` tính cho khung gốc 1080 px chiều ngang (video dọc) hoặc 1080 px chiều cao (video ngang).
   - Phần mô tả: viết đủ để một AI khác chỉ đọc file này cũng dựng ra video cùng phong cách.
   - Mục "Giới hạn": liệt kê hiệu ứng trong video mẫu mà tool chưa làm được (xem các tính năng được hỗ trợ trong `docs/timeline-format.md`) và cách thay thế.
8. **Báo cáo** cho người dùng: tóm tắt phong cách (5–8 gạch đầu dòng), đường dẫn file template, các điểm chưa chắc chắn.

## Lưu ý
- Không sửa, xóa file trong `preferences/`.
- Nếu template cùng tên đã tồn tại: hỏi người dùng muốn ghi đè hay tạo bản mới (`<Tên>_v2`).
