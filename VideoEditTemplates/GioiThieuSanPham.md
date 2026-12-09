---
name: GioiThieuSanPham
version: 1
created: 2026-12-10
sources: [preferences/GioiThieuSanPham1.mp4, preferences/GioiThieuSanPham2.mp4, preferences/GioiThieuSanPham3.mp4]
summary: >
  Video dọc 9:16 dài ~75-100s, 1 người dẫn nói thẳng vào camera (A-roll) giới thiệu một sản phẩm /
  công cụ AI theo từng bước. Lời nói liên tục từ đầu đến cuối; hình cắt xen B-roll (quay màn hình,
  ảnh chụp bài báo, cảnh minh họa). Hook bằng chữ to trong 1-3 giây đầu, chữ nhấn từ khóa xuyên suốt,
  kết bằng CTA "comment để mình gửi" + follow.

format:
  aspect: "9:16"
  width: 1080
  height: 1920
  fps: 30
  duration: {min: 60, typical: 85, max: 100}       # đo được: 74.3s, 97.7s, 86.8s

pacing:
  shot_length: {mean: 4.6, median: 3.4, min: 0.5, max: 16.6}   # trung vị của 3 video (median lần lượt 1.8 / 3.4 / 6.3)
  cuts_per_minute: 12                                         # đo được: 23.4 / 12.3 / 8.3
  hook_shots_first_3s: 1-5                                    # V1 cắt dồn 5 shot (0.6s/shot) ở hook, V2/V3 giữ 1 shot + chữ động
  acceleration: "dồn nhịp ở hook (0.6-1s/shot) và ở đoạn kể tin tức; chậm lại (5-10s) khi giải thích từng bước"
  beat_sync: false                                            # tỉ lệ cắt trúng beat ≈ ngẫu nhiên (0.48/0.43, 0.25/0.37, 0.58/0.43)
  speed_ramps: false
  jump_cuts: true                                             # cắt bỏ khoảng lặng, vấp, câu thừa trong A-roll

structure:
  - segment: hook
    share: 0.05
    shot_length: 0.8
    purpose: "Câu mở gây tò mò / chạm nỗi đau, nói trong 2-4 giây"
    footage: "người dẫn cận trung cảnh, cười, có cử chỉ tay; hoặc dồn 3-5 ảnh B-roll nhanh"
    text: "tiêu đề hook to 2 tầng (dòng nhỏ + dòng lớn) ở 1/4 trên khung, đúng lời đang nói"
    examples: ["Có thể bạn chưa biết...", "Hầu hết chúng ta đều dùng AI theo một kiểu...", "Hơn 1 phút hướng dẫn người mới..."]
  - segment: context
    share: 0.20
    shot_length: 2.0
    purpose: "Bối cảnh / vấn đề: vì sao chủ đề này quan trọng, nỗi đau của người xem"
    footage: "xen kẽ A-roll và B-roll minh họa (bài báo, số liệu, cảnh dùng sản phẩm)"
    text: "phụ đề + 1-2 cụm từ khóa nhấn"
  - segment: steps
    share: 0.55
    shot_length: 5.0
    purpose: "Trình bày sản phẩm / quy trình theo từng bước: 'Đầu tiên...', 'Bước 2...', 'Bước 3: ...'"
    footage: "B-roll quay màn hình / thao tác sản phẩm là chính, quay lại A-roll khi chuyển bước hoặc nêu nhận xét"
    text: "nhãn bước ('Bước 3: Tạo Knowledge Gap Report') + từ khóa của bước"
  - segment: twist
    share: 0.10
    shot_length: 3.0
    purpose: "Điểm nhấn / hiểu lầm phổ biến / 'phần cuối mới ấn tượng': nâng giá trị trước khi kết"
    footage: "A-roll, người dẫn nhìn thẳng camera"
    text: "cụm từ khóa to, 1-3 dòng"
  - segment: cta
    share: 0.10
    shot_length: 2.5
    purpose: "Kêu gọi: 'Comment để mình gửi quy trình / prompt', 'Follow mình để học thêm...'"
    footage: "A-roll, vẫy tay / chỉ tay; có thể B-roll sản phẩm lần cuối"
    text: "'Comment để mình gửi nha!' + 'Follow mình'"

transitions:
  default: cut
  others:
    - {type: hblur, duration: 0.2, when: "vào/ra cảnh đồ họa hoặc B-roll lớn (video mẫu dùng blur chuyển động)"}
    - {type: fade, duration: 0.25, when: "chuyển giữa các bước lớn, dùng ít"}
  fade_in: 0          # V3 mở bằng hiệu ứng mờ → rõ trong ~0.5s, có thể thay bằng clip đầu transition hblur
  fade_out: 0

framing:
  fit: cover
  anchor: center            # mặt người dẫn ở khoảng 1/3-1/2 trên khung
  punch_in_zoom: 1.1        # dùng ở jump cut trong A-roll để che vết cắt
  punch_in_frequency: "xen kẽ 1.0 ↔ 1.1 ở các jump cut liên tiếp của cùng một cảnh quay"
  broll_fit: "cover nếu B-roll dọc; blur nếu B-roll ngang (quay màn hình máy tính)"
  layouts:                      # overlay, xem preset trong docs/timeline-format.md
    - name: illus-top           # V1: khung minh họa phía trên (0.35-0.4 chiều cao), video người dẫn bị đẩy xuống
      preset: top-illus         # h 0.38, slide-down từ mép trên, push 0.2 (chỉnh để đỉnh đầu nằm ngay dưới khung)
      when: "đoạn thoại diễn giải thông tin cụ thể / có tính thời sự (quy trình, số liệu, thành phần, tin tức); KHÔNG dùng cho câu hỏi, câu dẫn, lời chào"
      timing: "vào 1s sau khi đoạn thoại bắt đầu, ở tới hết đoạn thoại đó"
    - name: screenshot          # V1/V3: ảnh chụp bài báo, tweet, giao diện app, viền trắng bo góc
      preset: screenshot
      when: "trích dẫn nguồn, bài báo, tweet; ảnh lấy từ Assets/"
    - name: presenter-card      # V3: nền màu nhấn nhạt, người dẫn trong thẻ bo góc nửa dưới, nội dung ở nửa trên
      layers: ["color:<nền nhạt> preset full", "A-roll preset bottom-card", "quay màn hình / ảnh preset top-card"]
      when: "phần các bước hướng dẫn, khi cần cả mặt người dẫn và màn hình thao tác"
    - name: sticker             # V2: sticker / logo / biểu tượng nhỏ cạnh người dẫn
      preset: sticker
      when: "nhắc tên sản phẩm, điểm nhấn cảm xúc; PNG nền trong suốt từ Assets/"
  layout_mix: "khoảng 40% thời lượng có overlay; không để 2 bố cục lớn đè nhau"

text:
  captions:
    enabled: true
    source: speech
    words_per_caption: 5
    style: {font: "Arial", bold: true, size: 54, color: "white", border_color: "black", border_width: 3,
            box: false, position: bottom, margin: 0.33, max_chars_per_line: 24, uppercase: false, animation: none}
  titles:
    - role: hook
      style: {font: "Arial", bold: true, size: 104, color: "white", border_color: "black", border_width: 4,
              position: top, margin: 0.10, max_chars_per_line: 14, uppercase: false, animation: fade}
    - role: keyword            # cụm từ khóa nhấn mạnh, nhãn bước
      style: {font: "Arial", bold: true, size: 76, color: "#7CFFB2", border_color: "black", border_width: 4,
              position: top, margin: 0.16, max_chars_per_line: 18, uppercase: false, animation: fade}
    - role: cta
      style: {font: "Arial", bold: true, size: 70, color: "white", border_color: "black", border_width: 4,
              box: true, box_color: "black@0.45", box_padding: 20, position: center, max_chars_per_line: 20,
              animation: fade}

audio:
  voice_track: true             # lời người dẫn đặt ở track audio role=voice, liên tục dưới cả B-roll
  original_audio: mute          # các clip video volume=0 (tiếng đã nằm ở voice track)
  original_volume: 0
  music: {use: true, mood: "nền nhẹ, công nghệ / lo-fi, không lời", bpm: "110-130", volume: 0.08}
  sfx: "whoosh nhẹ khi đồ họa / chữ to xuất hiện (tùy chọn)"

color:
  look: "tự nhiên, sáng vừa, hơi ấm; không lên màu đậm (bão hòa đo được thấp: 45-92/255)"
  brightness: 0.02
  contrast: 1.03
  saturation: 1.0
  gamma: 1.0
  lut: null

footage_selection:
  prefer: ["người dẫn nhìn thẳng camera, mặt rõ, đang cười / có cử chỉ tay",
           "quay màn hình đúng thao tác đang được nói tới",
           "ảnh chụp bài báo / số liệu khi nói tin tức",
           "cận tay thao tác trên laptop / điện thoại"]
  avoid: ["mờ", "tối", "rung", "đoạn người dẫn vấp, im lặng, nói lại câu",
          "B-roll không liên quan tới câu đang nói"]
---

# GioiThieuSanPham: Giới thiệu sản phẩm / công cụ có người dẫn

## Cảm nhận tổng thể
Kiểu video "creator công nghệ" trên TikTok / Reels / Shorts: một người dẫn thân thiện, nói nhanh, rõ, tự tin, xưng "mình", gọi người xem "bạn". Video có cảm giác **gọn, nhiều thông tin, không có chỗ chết**: mọi khoảng lặng đều bị cắt, mỗi ý có một hình minh họa. Người xem luôn có thứ để đọc trên màn hình (phụ đề + từ khóa) dù tắt tiếng.

Ba video mẫu có cùng khung sườn nhưng mỗi video một bộ nhận diện đồ họa riêng:
- **V1 (AGI):** tin tức. Tông tối xanh teal, chữ neon xanh lá, cắt rất nhanh, nhiều ảnh chụp bài báo.
- **V2 (Dola):** hướng dẫn quy trình. Tông be / xanh rêu, sticker kiểu scrapbook, chữ nghiêng serif + sans đậm.
- **V3 (Claude edit):** hướng dẫn từng bước. Tông kem / cam đào, thẻ kính mờ, chữ serif nghiêng màu cam.

Khi dựng: **giữ khung sườn và nhịp**, chọn **một màu nhấn** hợp với sản phẩm (mặc định xanh neon `#7CFFB2`; sản phẩm ấm thì dùng cam đào `#F4A261`; sản phẩm tự nhiên / giáo dục thì dùng xanh rêu `#9BC48A`).

## Kịch bản / tiến trình kể chuyện
1. **Hook (0-4s):** một câu gây tò mò hoặc chạm nỗi đau, kèm tiêu đề chữ to hiện theo lời. Không chào hỏi, không giới thiệu bản thân.
   - "Có thể bạn chưa biết, cả thế giới vừa bước qua..."
   - "Hầu hết chúng ta đều dùng AI theo một kiểu..."
   - "Hơn 1 phút hướng dẫn người mới..."
2. **Bối cảnh (~15s):** vì sao chuyện này quan trọng / mình đã gặp vấn đề gì → mình đổi cách làm. Xen B-roll minh họa dày.
3. **Các bước (~45s):** "Đầu tiên...", "Bước 2...", "Bước 3: ...", "Bước 4: ...". Mỗi bước có nhãn bước trên màn hình, B-roll quay màn hình đúng thao tác, quay về A-roll khi nhận xét.
4. **Điểm nhấn (~8s):** "Nhưng nhiều người tưởng...", "Phần cuối mới ấn tượng...". Một ý nâng giá trị, nói thẳng vào camera.
5. **CTA (~8s):** "Comment để mình gửi quy trình / prompt chi tiết nha", "Follow mình để học thêm nhiều mẹo về AI".

Nếu video raw chỉ có một đoạn quay nói liền mạch: giữ nguyên thứ tự lời nói (đây là kịch bản), chỉ cắt bỏ phần thừa. Không đảo câu nếu làm mất mạch.

## Luật cứng: không che mặt người đang nói
Overlay, sticker, chữ (kể cả tiêu đề hook, từ khóa, phụ đề) **không bao giờ được che mặt người đang nói**,
kể cả trong lúc đang trượt vào / ra. Ngoại lệ duy nhất: cảnh chèn full khung (người nói không có trên hình).
- Khung minh họa phía trên: dùng `push` để đẩy video chính xuống, không đặt đè lên mặt.
- Tiêu đề hook: phải vừa trong khoảng trống phía trên đỉnh đầu (giảm cỡ chữ / số dòng nếu cần) hoặc dưới cằm.
- Sau khi dựng, `tools/check_faces.py <project>` phải báo OK trước khi render bản cuối.

## Minh họa: chọn đoạn nào, xuất hiện lúc nào
- **Đoạn thoại** = một ý trọn vẹn của lời dẫn, ngăn cách bởi khoảng lặng hoặc chuyển ý (thường 1-3 câu).
  Chia transcript thành các đoạn thoại trước khi lên kịch bản.
- Chỉ minh họa đoạn thoại **diễn giải một thông tin cụ thể** hoặc có tính thời sự: quy trình sản xuất, thành phần,
  con số, kết quả, tin tức. Minh họa ở đó làm tăng độ tin cậy. **Không** minh họa câu hỏi mở đầu, câu dẫn, lời chào, lời cảm ơn.
- Thời điểm: minh họa bay vào **1s sau khi đoạn thoại bắt đầu** và ở tới **hết đoạn thoại** đó.
- Nội dung minh họa phải khớp đúng điều đang nói. Raw không có cảnh khớp → không chèn cảnh lạ để lấp chỗ;
  đề xuất quay bổ sung (xem `workflows/edit-video.md`, bước kiểm tra nguyên liệu).

## Quy tắc chọn cảnh & dựng
- **Lời nói là xương sống.** Dựng voice track trước (các đoạn A-roll đã cắt bỏ lặng / vấp, đặt nối nhau trên track audio `role: voice`), sau đó mới phủ hình lên.
- A-roll: cắt jump cut ở mỗi khoảng lặng > 0.3s. Hai đoạn liền nhau cùng góc máy thì đổi `zoom` 1.0 ↔ 1.1 để che vết cắt.
- B-roll: phủ lên khi lời nói nhắc tới thứ có thể minh họa (tên sản phẩm, thao tác, con số, bài báo). Mỗi B-roll dài 1.5-6s. Câu ngắn thì không chèn B-roll.
- Thứ tự B-roll phải khớp **đúng câu đang nói**. Không chèn B-roll lạ để lấp chỗ.
- Hook: nếu có nhiều B-roll mạnh, có thể dồn 3-5 cảnh × 0.6s như V1; nếu không, giữ A-roll + chữ hook to.
- CTA kết thúc trên A-roll (người dẫn nhìn camera).

## Chữ & phụ đề
- **Phụ đề** chạy suốt video theo lời nói: chữ trắng đậm, viền đen mảnh, 1-2 dòng, đặt ở khoảng 60-67% chiều cao khung (dưới cằm người dẫn, không che mặt), 4-6 từ mỗi lần. **Bắt buộc soát lại chính tả** phụ đề sau `captions.py`: Whisper nghe sai tên riêng và từ tiếng Anh (vd "Chatchivity" → "ChatGPT", "do dẹt" → "giao diện"). Sửa bằng `timeline.py set <id> text="..."`.
- **Tiêu đề hook**: 2 tầng (dòng nhỏ "Có thể" + dòng lớn "bạn chưa biết!"), đặt ở phần trên khung, hiện 1-3s đầu. Dùng 2 text item: role `hook` cho dòng lớn, `keyword` (cỡ nhỏ hơn) cho dòng nhỏ. Nếu khoảng trống trên đầu người dẫn hẹp (cận mặt), gộp thành 1 khối 2 dòng cỡ ~80 cho vừa, không để đè lên mũ / trán.
- **Từ khóa nhấn / nhãn bước**: 1-3 từ khóa mỗi 5-10 giây, màu nhấn, ở phần trên khung hoặc giữa khung khi đang là A-roll. Khi có phụ đề cùng lúc thì không đặt trùng vị trí.
- Chữ xuất hiện đồng bộ với đúng lúc từ đó được nói.

## Âm thanh
- Lời người dẫn rõ, to đều, là lớp chính. Nhạc nền rất nhỏ (~8%), không lời. Có thể không dùng nhạc nếu không có file phù hợp.
- Không giữ tiếng gốc của B-roll.

## Những điều KHÔNG làm
- Không mở đầu bằng logo / intro / lời chào.
- Không để khoảng lặng, câu nói vấp, câu lặp lại.
- Không dùng chuyển cảnh lòe loẹt (xoay, lật, pixel). Chủ yếu là cắt thẳng.
- Không để chữ che mặt người dẫn.
- Không lên màu đậm / filter mạnh.

## Ghi chú từ từng video mẫu
- **GioiThieuSanPham1 (74s, AGI / GPT-6):** 30 shot, 23 cắt/phút; hook dồn 5 shot 0.6s (A-roll + ảnh bài báo chia đôi khung). Phụ đề xanh neon hiện theo từng từ. Nhiều thẻ đồ họa toàn màn hình nền teal tối với tiêu đề chữ hoa xanh. Có cảnh B-roll stock điện ảnh. Một thẻ đồ họa dài 15s ở giữa video.
- **GioiThieuSanPham2 (98s, app Dola):** 21 shot, 12 cắt/phút; shot mở đầu dài 16.6s là A-roll với sticker và chữ động thay đổi liên tục. Phần giữa là quay màn hình laptop / điện thoại theo từng bước (nhãn "Bước 3: ...", "Bước 4: ..."). Chữ nghiêng serif trắng + sans đậm. Kết: "Quy trình & Prompt - Cmt để mình gửi nha!".
- **GioiThieuSanPham3 (87s, edit video với Claude):** 13 shot, 8 cắt/phút; người dẫn đặt trong khung bo góc ở nửa dưới, nửa trên là quay màn hình trên nền kem. Hook có các thẻ video nghiêng hai bên. Chữ serif nghiêng cam đào. Kết bằng thẻ "follow mình" mờ.

## Bố cục overlay
- **illus-top** (V1): `add-overlay --source <B-roll> --in <giây> --start S --end E --preset top-illus`. Khung cao 0.38, video người dẫn trượt xuống cùng lúc (push), phụ đề trượt theo. B-roll dọc bị cắt thành dải ngang: chọn vùng cắt có chủ thể, hoặc dựng sẵn clip minh họa 1080x730 vào `Assets/` (ghép nhiều cảnh ngắn, quay chậm, zoom ảnh tĩnh).
- **screenshot** (V1, V3): ảnh bài báo / tweet / giao diện trong `Assets/`, `--preset screenshot`. Có thể đặt trên A-roll hoặc trên nền `presenter-card`.
- **presenter-card** (V3): 3 lớp theo thứ tự: `color:#F6E7DA --preset full` (nền; đổi màu theo màu nhấn), A-roll `--preset bottom-card` với `--in` khớp voice track để môi khớp tiếng, nội dung `--preset top-card` hoặc `screenshot`. Track video chính bên dưới có thể là A-roll bất kỳ (bị che hoàn toàn).
- **sticker** (V2): PNG nền trong suốt, `--preset sticker`, có thể `--rotate -10` cho vui mắt, đặt ở 1/4 trên hoặc cạnh người dẫn, 1.5-3s.
- Không có ảnh phù hợp trong `Assets/` thì dùng bố cục split-top với B-roll video, hoặc báo người dùng chuẩn bị ảnh.

## Giới hạn (tool hiện tại chưa làm được → cách thay thế)
| Trong video mẫu | Tool hiện tại | Cách thay thế |
|---|---|---|
| Thẻ đồ họa chuyển động (motion graphics) | Không có | Khối màu (`color:` overlay) + ảnh + chữ `keyword` to |
| Phụ đề tô màu theo từng từ (karaoke) | Phụ đề hiện theo cụm | Cụm 4-5 từ, chữ trắng viền đen |
| Chữ động (bật, trượt, gõ chữ), font serif nghiêng | Chỉ fade; font tùy máy | `animation: fade`; muốn serif nghiêng thì đặt font tương ứng (vd "Times New Roman" + `bold: false`) hoặc thêm file vào `fonts/` |
| Sticker động (GIF / video nền trong suốt), hiệu ứng nảy (pop) | Ảnh tĩnh, trượt + mờ | Sticker PNG tĩnh với `slide-up` |
| Thẻ kính mờ (glassmorphism), đổ bóng | Không có blur nền cục bộ / bóng | Khối màu bán trong suốt (`opacity` 0.6-0.8) + bo góc |
| Chuyển cảnh blur chuyển động | `hblur` của FFmpeg (gần giống) | `transition: hblur:0.2` |
