# Định dạng Template Edit Video

Mỗi template là một file `VideoEditTemplates/<TênTemplate>.md` gồm 2 phần:

1. **Khối YAML ở đầu file (frontmatter)**: thông số đo được, dùng gần như nguyên văn khi dựng timeline.
   Giữ đúng tên khóa để kết quả ổn định giữa các lần chạy.
2. **Phần mô tả bằng lời**: "linh hồn" của phong cách, những gì số liệu không nói được.

Tên template: không dấu, không khoảng trắng (vd `VlogNhanh`, `ReviewSanPham`).

---

## Mẫu

```markdown
---
name: VlogNhanh
version: 1
created: 2026-12-10
sources: [preferences/a.mp4, preferences/b.mp4]     # video mẫu đã phân tích
summary: Vlog dọc 9:16 nhịp nhanh, cắt theo beat, phụ đề to giữa dưới, màu tươi

format:
  aspect: "9:16"
  width: 1080
  height: 1920
  fps: 30
  duration: {min: 20, typical: 35, max: 60}          # giây

pacing:
  shot_length: {mean: 1.6, median: 1.4, min: 0.4, max: 4.0}
  cuts_per_minute: 38
  hook_shots_first_3s: 3                             # số shot trong 3 giây đầu
  acceleration: "nhanh ở hook và cao trào, chậm hơn ở phần giới thiệu"
  beat_sync: true                                    # cắt theo beat nhạc
  speed_ramps: false

structure:                                           # các phân đoạn kịch bản, theo thứ tự
  - segment: hook
    share: 0.10                                      # tỉ lệ thời lượng
    shot_length: 0.8
    purpose: "Gây tò mò trong 2-3 giây đầu"
    footage: "cảnh đẹp nhất / hành động mạnh / kết quả cuối cùng"
    text: "câu hook ngắn, chữ to ở giữa"
  - segment: body
    share: 0.75
    shot_length: 1.8
    purpose: "Kể theo trình tự thời gian"
    footage: "toàn cảnh → cận cảnh xen kẽ"
    text: "phụ đề theo lời nói"
  - segment: outro
    share: 0.15
    shot_length: 2.5
    purpose: "Kết + kêu gọi hành động"
    footage: "cảnh tổng kết, người nói nhìn camera"
    text: "CTA: Follow để xem phần 2"

transitions:
  default: cut                                       # cut = cắt thẳng
  others:                                            # loại trong docs/timeline-format.md
    - {type: fade, duration: 0.3, when: "đổi địa điểm / đổi phân đoạn"}
  fade_in: 0
  fade_out: 0.5

framing:
  fit: cover                                         # cover | contain | blur
  punch_in_zoom: 1.15                                # zoom cắt nhảy cho cảnh nói chuyện, 1 = không dùng
  punch_in_frequency: "mỗi 2-3 câu nói"
  layouts:                                           # bố cục overlay hay dùng (preset trong docs/timeline-format.md)
    - {name: split, preset: top-half, when: "B-roll minh họa trong khi người dẫn vẫn nói"}
    - {name: sticker, preset: sticker, when: "nhắc tên sản phẩm / logo"}

text:
  captions:
    enabled: true
    source: speech                                   # speech (theo lời nói) | none
    words_per_caption: 4
    style: {font: "Arial", bold: true, size: 72, color: "white", border_color: "black",
            border_width: 5, box: false, position: bottom, margin: 0.22,
            max_chars_per_line: 22, uppercase: false, animation: none}
  titles:
    - {role: hook, style: {font: "Arial", bold: true, size: 96, color: "#FFE600",
       border_color: "black", border_width: 6, position: center, uppercase: true}}

audio:
  original_audio: keep                               # keep | duck | mute
  original_volume: 1.0
  music: {use: true, mood: "sôi động, lo-fi", bpm: 110, volume: 0.25}
  sfx: "whoosh ở chuyển cảnh lớn"

color:
  look: "tươi, tương phản nhẹ, hơi ấm"
  brightness: 0.02
  contrast: 1.05
  saturation: 1.2
  gamma: 1.0
  lut: null                                          # đường dẫn .cube nếu có

footage_selection:
  prefer: ["có người/khuôn mặt", "chuyển động", "ánh sáng tốt"]
  avoid: ["mờ", "tối", "rung mạnh", "đoạn không có gì xảy ra"]
---

# VlogNhanh

## Cảm nhận tổng thể
...mô tả bằng lời: nhịp, cảm xúc, "chất" của video...

## Kịch bản / tiến trình kể chuyện
...mô tả chi tiết từng phân đoạn, các mẫu câu hook/CTA thường dùng...

## Quy tắc chọn cảnh
...

## Chữ & phụ đề
...

## Những điều KHÔNG làm
...

## Ghi chú từ từng video mẫu
- a.mp4: ...
- b.mp4: ...

## Giới hạn
Những yếu tố trong video mẫu mà tool chưa làm được (vd sticker động, hiệu ứng 3D...) và cách thay thế gần nhất.
```

## Ánh xạ sang `project.json`

| Template | project.json |
|---|---|
| `format.width/height/fps` | `settings.width/height/fps` (`timeline.py init --aspect`) |
| `transitions.fade_in/fade_out` | `settings.fade_in/fade_out` |
| `color.*` | `settings.color.*` |
| `text.captions.style` | `styles.caption` |
| `text.titles[].style` | `styles.<role>` (vd `styles.hook`) |
| `framing.fit`, `punch_in_zoom` | `fit`, `zoom` của từng clip |
| `transitions.others` | `transition` của từng clip |
| `audio.original_volume`, `music.volume` | `volume` của clip / của audio |
| `structure[].segment` | `note` của clip |
| `framing.layouts` | các mục trong `overlay` (dùng preset của `timeline.py add-overlay`) |
