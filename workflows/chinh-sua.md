# Quy trình: Chỉnh sửa video theo lời người dùng

Áp dụng khi người dùng yêu cầu sửa một project đang làm ("cắt ngắn intro", "đổi chữ ở giây 5",
"cảnh thứ 3 thay bằng cảnh khác", "nhạc nhỏ lại"...). Người dùng có thể đang mở Editor cùng lúc.

## Các bước

1. **Xác định project**: project người dùng nói tới; nếu không rõ thì project sửa gần nhất trong `projects/`.
2. **Đọc trạng thái mới nhất**: `.venv\Scripts\python tools\timeline.py <project> show`
   (mỗi lần trước khi sửa, vì người dùng có thể vừa sửa trên Editor).
3. **Quy đổi yêu cầu → lệnh**. Người dùng thường nói theo **thời gian trên video thành phẩm**; cột đầu của `show` là thời gian đó.
   | Yêu cầu | Lệnh |
   |---|---|
   | Cắt đôi ở giây 5.2 | `split --at 5.2 --timeline` |
   | Cắt bớt 0.5s cuối clip v3 | `trim v3 --end-delta -0.5` |
   | Bỏ clip | `remove v3` |
   | Đổi thứ tự | `move v5 --to 0` |
   | Nhanh / chậm | `set v3 speed=1.5` |
   | Tắt tiếng clip | `set v3 volume=0` |
   | Chuyển cảnh | `set v4 transition=fade:0.4` / `transition=none` |
   | Zoom / khung | `set v2 zoom=1.2 anchor=top` / `fit=blur` |
   | Màu clip | `set v2 color.brightness=0.05 color.saturation=1.2` |
   | Màu toàn video | `set-setting color.saturation=1.15` |
   | Sửa chữ | `set t4 text="Nội dung mới" start=3 end=5` |
   | Kiểu chữ chung | `set-setting styles.caption.size=80 styles.caption.color="#FFE600"` |
   | Dời chữ / nhạc | `shift t4 t5 --by 0.5` |
   | Nhạc nhỏ lại | `set a1 volume=0.15` |
   | Thay cảnh | xem `.cache/raw_index/*/notes.md` và `summary.md` để chọn đoạn khác → `set v3 source=RawVideos/B.mp4 in=12.0 out=14.5` |
   | Làm lại phụ đề | `tools\captions.py <project>` |
   | Chèn minh họa phía trên (đẩy người nói xuống) | `add-overlay --source RawVideos/B.mp4 --in 12 --start 5 --end 9 --preset top-illus` (chỉnh `--push`) |
   | Chèn ảnh chụp / bài báo | `add-overlay --source Assets/bao.png --start 5 --end 8 --preset screenshot` |
   | Thêm sticker / logo | `add-overlay --source Assets/logo.png --start 0 --end 2 --preset sticker --x 0.8 --y 0.15` |
   | Dời / to nhỏ / bo góc overlay | `set o2 y=0.3 w=0.7 radius=40 border=6:white animation=fade` |
   | Đưa overlay lên trên / xuống dưới | `move o2 --to 0` (0 = lớp dưới cùng) |
4. **Thực hiện** bằng `tools\timeline.py <project> ...`. Gặp lỗi `revision` (người dùng vừa sửa trên Editor): chạy lại `show` rồi làm lại.
5. **Kiểm tra**: nếu cần nhìn kết quả: `render.py <project> --preview` (chỉ render lại các clip đã đổi, nhanh), rồi `frames.py` quanh vùng vừa sửa. Nếu đã đổi overlay, chữ, zoom/anchor: chạy `check_faces.py <project>` (luật cứng: không che mặt người nói).
6. **Báo lại ngắn gọn**: đã đổi gì (id, thời gian). Editor đang mở sẽ tự tải lại.

## Nguyên tắc
- Chỉ đổi đúng phần được yêu cầu.
- Yêu cầu mơ hồ ("làm cho sôi động hơn"): đề xuất 2–3 thay đổi cụ thể rồi làm luôn, sau đó báo cách hoàn tác.
- Hoàn tác: `timeline.py <project> undo` (quay về revision ngay trước), hoặc `history` rồi `restore <rev>` để về một mốc xa hơn. Mỗi lần lưu đều được giữ lại (50 bản gần nhất trong `projects/<project>/.history/`).
