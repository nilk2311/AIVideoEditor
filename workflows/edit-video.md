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
4. **Lên kịch bản dựng** (viết ngắn ra trước khi làm):
   - Thời lượng đích: theo yêu cầu người dùng, nếu không thì `format.duration.typical`, nhưng không vượt quá lượng nguyên liệu tốt.
   - Chia thời lượng theo `structure[].share`; mỗi phân đoạn chọn cảnh khớp `footage`, độ dài shot theo `shot_length`.
   - Nếu có lời nói: giữ trọn câu nói (dùng transcript để đặt `in`/`out` ở khoảng lặng), không cắt giữa từ.
   - Nếu `pacing.beat_sync` và có nhạc: đặt điểm cắt gần beat của nhạc.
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
   Xem sheet: khung hình có bị crop mất chủ thể không (đổi `anchor` hoặc `fit`), chữ có che mặt không, có đoạn đen hoặc lặp không. Sửa bằng `timeline.py` rồi render lại.
9. **Render bản cuối**: `.venv\Scripts\python tools\render.py <project>`.
10. **Báo cáo**: đường dẫn video, thời lượng, bảng tóm tắt phân đoạn → clip nào, những điểm lệch khỏi template (và lý do), gợi ý chỉnh sửa tiếp.

## Lưu ý
- Không sửa, xóa file trong `RawVideos/`.
- Nguyên liệu không đủ cho một phân đoạn: dùng cảnh gần nhất, kéo dài shot, hoặc rút ngắn tổng thời lượng. Không lặp lại cùng một đoạn trừ khi template có lặp.
- Video raw khác tỉ lệ khung: dùng `fit: cover` với `anchor` hợp lý; nếu crop mất chủ thể thì dùng `fit: blur`.
