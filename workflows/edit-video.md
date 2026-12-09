# Quy trình: Dựng video raw theo Template

**Đầu vào:** tên template, danh sách video raw (thường trong `RawVideos/`), tùy chọn: tên project, thời lượng mong muốn, nhạc nền, nội dung/thông điệp.
**Đầu ra:** `projects/<project>/project.json` và `output/<project>.mp4`.

Tên project mặc định: `<TênTemplate>_<yyyymmdd-HHMM>`.

## Các bước

1. **Đọc template** `VideoEditTemplates/<TênTemplate>.md` (cả YAML và phần mô tả) và `docs/timeline-format.md`.
2. **Đánh chỉ mục video raw**:
   ```
   .venv\Scripts\python tools\index_raw.py RawVideos\A.mp4 RawVideos\B.mp4 --language vi
   ```
   Video đã có trong cache sẽ được bỏ qua (nhanh).
3. **Hiểu nguyên liệu**: đọc `.cache/raw_index/_overview.md`, rồi `summary.md` của từng video, xem `sheet_*.jpg`.
   - Mỗi ô trong sheet là 1 đoạn, có nhãn `#i start-end` = thời gian trong file nguồn.
   - **Ghi lại mô tả** từng đoạn vào `.cache/raw_index/<tên>/notes.md` (vd `#3 0:12.0-0:15.5: cận mặt, cười, đẹp cho hook`). Lần sau đọc lại notes, khỏi xem lại ảnh.
   - Bỏ qua các đoạn có cảnh báo `mờ`, `tối`, `rung` trừ khi không còn lựa chọn.
   - **Đánh dấu vùng mặt người nói** vào `.cache/raw_index/<tên>/faces.json` (mỗi cảnh quay: khoảng giây nguồn +
     box `[x0,y0,x1,y1]` tỉ lệ 0-1, tính cả tóc / mũ và cằm; ước lượng trên khung hình có lưới). Dùng cho `check_faces.py`.
     Khoảng thời gian không ghi = không có người nói trên hình.
4. **Lên kịch bản dựng** (viết ngắn ra trước khi làm):
   - Thời lượng đích: theo yêu cầu người dùng, nếu không thì `format.duration.typical`, nhưng không vượt quá lượng nguyên liệu tốt.
   - Chia thời lượng theo `structure[].share`; mỗi phân đoạn chọn cảnh khớp `footage`, độ dài shot theo `shot_length`.
   - Nếu có lời nói: giữ trọn câu nói (dùng transcript để đặt `in`/`out` ở khoảng lặng), không cắt giữa từ.
   - Nếu `pacing.beat_sync` và có nhạc: đặt điểm cắt gần beat của nhạc.
   - Chia lời dẫn thành **đoạn thoại** (ý trọn vẹn), ghi rõ đoạn nào cần minh họa / B-roll theo quy tắc của template,
     và cảnh nào trong raw dùng cho nó.

4b. **Kiểm tra nguyên liệu — DỪNG nếu thiếu (bắt buộc).**
   So kịch bản với raw. Nếu có phân đoạn của template hoặc đoạn thoại cần minh họa mà raw **không có cảnh phù hợp**
   (vd thiếu cảnh nhà máy, cảnh dùng sản phẩm, thiếu câu CTA), thì **không dựng tiếp**. Thay vào đó:
   - Viết `projects/<project>/de-xuat-quay-bo-sung.md` gồm:
     1. Kịch bản dự kiến: bảng đoạn thoại → cảnh đang có / cảnh còn thiếu.
     2. Danh sách cảnh cần quay bổ sung: mỗi cảnh ghi mục đích (minh họa đoạn thoại nào), mô tả khung hình
        (góc máy, cỡ cảnh, chủ thể, chuyển động máy), thời lượng tối thiểu, quay dọc 9:16 hay ngang, lưu ý ánh sáng.
     3. Lời thoại cần quay thêm (nếu thiếu hook / CTA / ý quan trọng), viết sẵn câu gợi ý.
     4. Phương án dựng tạm nếu người dùng không quay thêm được (và đánh đổi của nó).
   - Báo người dùng và **chờ quyết định**: quay bổ sung rồi dựng, hay dựng ngay với nguyên liệu hiện có.
   Mục đích: tránh dựng đi dựng lại tốn token. Chỉ bỏ qua bước dừng khi người dùng đã nói rõ "cứ dựng với cái đang có".
5. **Tạo project và dựng timeline**:
   ```
   .venv\Scripts\python tools\timeline.py <project> init --aspect 9:16 --template <TênTemplate>
   ```
   Sau đó viết bản nháp đầy đủ vào `projects/<project>/draft.json` (settings, styles, video, text, audio theo bảng ánh xạ trong `_FORMAT.md`) rồi:
   ```
   .venv\Scripts\python tools\timeline.py <project> import projects\<project>\draft.json
   ```
   `import` sẽ kiểm tra lỗi (in/out vượt độ dài nguồn, chuyển cảnh quá dài...) và từ chối lưu nếu sai; sửa nháp rồi import lại.
   - Mỗi clip ghi `note` = tên phân đoạn (hook/body/outro...).
   - Nếu template có `audio.voice_track: true` (lời nói liên tục dưới B-roll): đặt các đoạn lời nói vào `audio` với `"role": "voice"` (nối tiếp nhau trên timeline), cho mọi clip video `volume: 0`. Clip A-roll phải có `in` khớp với đoạn voice cùng thời điểm để môi khớp tiếng.
   - B-roll đè lên A-roll (chia khung, thẻ bo góc, ảnh chụp, sticker): đặt trong `overlay` theo `framing.layouts` của template (xem preset trong `docs/timeline-format.md`). Ảnh, sticker, logo lấy từ `Assets/`; thiếu thì báo người dùng, không tự tải.
6. **Phụ đề** (nếu `text.captions.enabled` và `source: speech`):
   ```
   .venv\Scripts\python tools\captions.py <project> --words <words_per_caption>
   ```
   Tiêu đề / hook text / CTA thêm bằng `timeline.py <project> add-text ... --style <role>`.
7. **Nhạc nền**: nếu người dùng đưa nhạc hoặc có file phù hợp trong `Music/`: `timeline.py <project> add-audio --source Music\x.mp3 --volume <music.volume> --fade-out 1.5`. Không có nhạc thì báo cho người dùng, không tự tải từ internet.
8. **Render thử và tự kiểm tra**:
   ```
   .venv\Scripts\python tools\render.py <project> --preview
   .venv\Scripts\python tools\frames.py output\<project>_preview.mp4 --every 1 --sheet
   ```
   ```
   .venv\Scripts\python tools\check_faces.py <project>
   ```
   `check_faces.py` phải báo **OK** (luật cứng: không overlay / chữ nào che mặt người đang nói, kể cả lúc trượt vào/ra).
   Xem sheet: khung hình có bị crop mất chủ thể không (đổi `anchor` hoặc `fit`), có đoạn đen hoặc lặp không. Sửa bằng `timeline.py` rồi render lại.
9. **Render bản cuối**: `.venv\Scripts\python tools\render.py <project>`.
10. **Báo cáo**: đường dẫn video, thời lượng, bảng tóm tắt phân đoạn → clip nào, những điểm lệch khỏi template (và lý do), gợi ý chỉnh sửa tiếp.

## Lưu ý
- Không sửa, xóa file trong `RawVideos/`.
- Nguyên liệu không đủ: xem bước 4b (dừng và đề xuất quay bổ sung). Khi người dùng đồng ý dựng với cái đang có: dùng cảnh gần nhất, kéo dài shot, hoặc rút ngắn tổng thời lượng. Không lặp lại cùng một đoạn trừ khi template có lặp.
- Video raw khác tỉ lệ khung: dùng `fit: cover` với `anchor` hợp lý; nếu crop mất chủ thể thì dùng `fit: blur`.
