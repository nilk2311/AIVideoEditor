# Định dạng Timeline (`projects/<tên>/project.json`)

`project.json` là **nguồn dữ liệu duy nhất** của một sản phẩm video. AI (qua `tools/timeline.py`),
Editor thủ công và bộ render (`tools/render.py`) đều đọc/ghi file này.

```jsonc
{
  "schema": "aive.timeline/1",
  "revision": 12,                 // tăng 1 sau mỗi lần ghi — dùng để phát hiện sửa chồng chéo
  "name": "demo",
  "template": "VlogNhanh",        // tên template đã dùng (tham khảo)
  "settings": {
    "width": 1080, "height": 1920, "fps": 30,
    "background": "black",        // màu nền khi fit=contain
    "fade_in": 0,                 // giây, fade từ đen ở đầu video
    "fade_out": 0.5,              // giây, fade về đen ở cuối video
    "color": { "brightness": 0, "contrast": 1, "saturation": 1, "gamma": 1, "lut": null }
  },
  "styles": {                     // kiểu chữ dùng lại cho text
    "caption": {
      "font": "Arial", "bold": true, "size": 64,
      "color": "white", "border_color": "black", "border_width": 4,
      "box": false, "box_color": "black@0.5", "box_padding": 16,
      "position": "bottom",       // top | center | bottom
      "margin": 0.18,             // khoảng cách tới mép (tỉ lệ chiều cao) cho top/bottom
      "max_chars_per_line": 26,   // tự xuống dòng
      "uppercase": false,
      "animation": "none"         // none | fade
    }
  },
  "video": [                      // track chính, các clip nối tiếp nhau theo thứ tự
    {
      "id": "v1",
      "source": "RawVideos/a.mp4",
      "in": 3.2, "out": 5.8,      // giây trong file nguồn
      "speed": 1.0,               // 2.0 = nhanh gấp đôi
      "volume": 1.0,              // âm thanh gốc của clip, 0 = tắt
      "fit": "cover",             // cover (cắt cho đầy khung) | contain (viền nền) | blur (nền mờ)
      "zoom": 1.0,                // >1 = phóng to (punch-in), chỉ với cover
      "anchor": "center",         // vùng giữ lại khi crop: center | top | bottom | left | right
      "transition": null,         // chuyển cảnh TỪ clip trước VÀO clip này: {"type": "fade", "duration": 0.3}
      "color": null,              // chỉnh màu riêng clip: {"brightness": 0.05, "saturation": 1.2}
      "note": "hook"              // ghi chú: thuộc phân đoạn nào của template
    }
  ],
  "overlay": [                    // lớp đè lên video chính (dưới chữ); phần tử sau đè lên phần tử trước
    {
      "id": "o1",
      "source": "RawVideos/screen.mp4", // video, ảnh (.png có nền trong suốt, .jpg...) hoặc "color:#F6E7DA" (khối màu)
      "start": 3.0, "end": 8.0,   // giây trên timeline
      "in": 12.0, "speed": 1.0,   // chỉ với video nguồn
      "x": 0.5, "y": 0.25,        // TÂM của lớp, tỉ lệ khung (0-1)
      "w": 1.0, "h": 0.5,         // kích thước, tỉ lệ khung; h = null → giữ tỉ lệ của nguồn
      "fit": "cover",             // khi có cả w và h: cover (cắt cho đầy) | contain (vừa trong khung, nền trong suốt)
      "radius": 0,                // bo góc, px trên khung gốc
      "border": null,             // viền: {"width": 6, "color": "white"}
      "opacity": 1.0, "rotate": 0,
      "animation": "none",        // none | fade (mờ dần) | slide-up | slide-down | slide-left | slide-right (trượt vào, trượt ra)
      "anim_duration": 0.3,
      "push": 0.0,                // đẩy video chính xuống (tỉ lệ chiều cao khung) trong lúc overlay hiện; 0 = không đẩy
      "note": ""
    }
  ],
  "text": [                       // chữ / phụ đề, thời gian theo timeline thành phẩm
    { "id": "t1", "text": "Câu mở đầu", "start": 0.0, "end": 2.4, "style": "caption", "override": { "size": 80 } }
  ],
  "audio": [                      // nhạc nền / SFX, thời gian theo timeline thành phẩm
    { "id": "a1", "source": "Music/bg.mp3", "in": 0, "start": 0, "end": null,
      "volume": 0.3, "fade_in": 0.5, "fade_out": 1.0, "loop": false,
      "role": "music" }           // music | voice | sfx — "voice" = lời thoại, captions.py lấy phụ đề từ đây
  ]
}
```

## Quy tắc thời gian

- Độ dài clip trên timeline = `(out - in) / speed`.
- Clip có `transition` sẽ **chồng lên** cuối clip trước `transition.duration` giây, nên tổng thời lượng
  = tổng độ dài clip − tổng thời lượng chuyển cảnh.
- `transition.duration` phải nhỏ hơn độ dài của cả hai clip liền kề.
- `end: null` của audio = chạy tới hết video.

## Loại chuyển cảnh (`transition.type`)

`fade`, `fadeblack`, `fadewhite`, `dissolve`, `wipeleft`, `wiperight`, `wipeup`, `wipedown`,
`slideleft`, `slideright`, `slideup`, `slidedown`, `smoothleft`, `smoothright`, `smoothup`, `smoothdown`,
`circleopen`, `circleclose`, `radial`, `pixelize`, `zoomin`, `hblur`, `distance`
(là các hiệu ứng `xfade` của FFmpeg). Không có `transition` = cắt thẳng (hard cut).

## Overlay: thứ tự lớp và preset

Thứ tự vẽ: track video chính (đã chỉnh màu) → đẩy xuống theo `push` → overlay theo thứ tự trong danh sách → fade đầu/cuối → chữ.

**Push:** overlay có `push > 0` làm video chính trượt xuống đúng lúc overlay trượt vào (cùng `anim_duration`,
cùng đường cong ease-out) và trượt lên lại khi overlay ra. Overlay `slide-down` có push sẽ bay vào từ mép trên khung.
Chữ đặt `position` bottom/center (phụ đề) trượt xuống theo video chính, tối đa tới 95% chiều cao khung;
chữ `top` đứng yên. Mức push nên vừa đủ để đỉnh đầu người nói nằm ngay dưới khung minh họa
(thường 0.15-0.25); đẩy quá nhiều sẽ dồn mặt xuống chỗ phụ đề. Kiểm tra bằng `tools/check_faces.py`.
Đổi lớp bằng `timeline.py <project> move <id> --to <vị trí>`.

`timeline.py <project> add-overlay --preset <tên>` có sẵn các bố cục (tham số khác ghi đè preset):

| preset | bố cục |
|---|---|
| `full` | phủ toàn khung |
| `top-half` / `bottom-half` | chia đôi khung: nửa trên / nửa dưới |
| `top-card` | thẻ bo góc ở phần trên (B-roll phía trên người dẫn) |
| `bottom-card` | thẻ bo góc ở nửa dưới (người dẫn trong khung, phía trên là nội dung) |
| `screenshot` | ảnh chụp màn hình / bài báo, giữ tỉ lệ, viền trắng, bo góc, trượt xuống |
| `sticker` | ảnh nhỏ (PNG trong suốt), giữ tỉ lệ, trượt lên |
| `top-illus` | khung minh họa phía trên, cao 0.38 khung, trượt từ mép trên vào, **đẩy video chính xuống 0.2** để không che mặt |
| `pip` | khung nhỏ ở góc (picture-in-picture) |

Bố cục "người dẫn trong khung bo góc trên nền màu": overlay `color:#...` preset `full` → overlay A-roll preset `bottom-card` → overlay ảnh/video preset `top-card` hoặc `screenshot`.
Tiếng của overlay video không được dùng; lời thoại đặt ở track audio (`role: voice`).

Ảnh, sticker, logo đặt trong thư mục `Assets/`.

## Màu

`color` nhận: `white`, `black`, `#RRGGBB`, và độ trong suốt dạng `black@0.5`.

## Font

`font` là tên font đã cài trên máy (`Arial`, `Segoe UI`, `Tahoma`...) hoặc đường dẫn tới file `.ttf`.
Font tự thêm có thể đặt vào thư mục `fonts/`. Font phải hỗ trợ tiếng Việt.
