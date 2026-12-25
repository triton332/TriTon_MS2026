# Kiến trúc ứng dụng | Từ v13.1 đến v13.2

## S18 · Render pipeline

`render_quality.py` kiểm policy session, target Mbps theo pixel/fps, chọn GPU bằng encode một khung thử đúng kích cỡ; CPU mặc định. FFmpeg output RGB24 → H.264 yuv420p + AAC; bitrate VBR; validate frame count/FPS/exact video duration, channels/sample rate/AAC block tolerance/start timestamps. Kiểm dung lượng ước tính và publish exclusive sau probe. Telemetry render lưu trong record lịch sử, không thêm project schema; mở snapshot tái chọn policy. `render_quality.js` tạo Float32 block peak max 64 mẫu/channel max, chỉ tối ưu range query waveform, giữ chính xác; FFT S14 giữ nguyên. Cache một raw RGB frame liên tiếp khi compositor.frame_key bằng nhau gồm mức visualizer, cue, layer alpha; bỏ cache khi motion/sequence/animation/logo động hoặc typography chưa ổn định; không giảm frame count. Native CPU compositing vẫn giữ, GPU chỉ phần encode. Render time đo native encode gồm probe/prepare/verify, không gồm JS/UI prep. Disk estimate không phải giới hạn kích thước VBR.


## S17 · Template / Brand Kit

`templates.js` xây 8 recipe visual-only từ registry S14/S16, 3 bố cục x/y theo tỷ lệ. `mergeTemplate` sao chép design và whitelist preset/motion/logo/layouts/typography/visualizer, chỉ tạo composition mặc định nếu chưa có, không ghi cues, asset ref, sequence, animation, thời điểm clip hoặc master. Settings whitelist theme/tint/mode/amp và tùy chọn aspect. Brand Kit đổi title/artist fill và visualizer palette, không ghi logo/tên. `templates.py` kiểm tra schema TriTonTemplate/1 và validator S16, stores atomic `mv-templates.json` trong profile máy, không thuộc archive kho; xuất/import một template JSON <=256 KiB, từ chối trùng tên, không ghi đè. Không đổi schema project/snapshot, dữ liệu đã áp dụng tương thích S16. Preview template dùng stock scene và mức minh họa tĩnh, không phải full live composite; xác minh output bằng native renderer. Tên template không theo project; lịch sử dùng legacy preset.


## S16 · Typography V1 (TriTon/6)

`typography.js` / `typography.py` registry 20 transform (dx/dy theo đơn vị 1440, scale x/y, alpha). Cấu hình `typography={version:1,layers:{title|artist|caption: style}}` tuỳ chọn, mỗi style có font 0–2, fill/second/outline hex, gradient bool, stroke/shadow, case, motion, ms, strength. Tất cả tỷ lệ dùng cùng style/motion; layout x/y/size riêng. Render Qt tạo plate tĩnh có font/gradient/outline/shadow; caption strip mở rộng vùng đệm. `mv.textAnchors` lấy x/y từng lớp từ layout xuất, snapshot đối chiếu. Python crop plate, transform quanh anchor, resize bicubic, paste với alpha motion × alpha lớp. JS dùng canvas transform cùng anchor và công thức. P=(ms−start)/min(ms cấu hình, nửa khoảng hiển thị), clamp [0,1]. Caption reset khi cue mới, blank cue ẩn. UI preview giữa khung độc lập; actual MV dùng playhead. Không thêm ref, không đổi trường layout cũ. TriTon/6 bắt buộc khi xuất hiện typography; giữ validator 1–5. Native resize mỗi frame khác chút antialias canvas, chưa benchmark MV 4K dài.

## S15 · Lyric editor (không đổi schema)

`studio/lyrics.js` giữ draft {time:null hoặc integer ms,text}; tất cả thao tác chỉ trên draft, undo snapshot tối đa 50. Chuyển LRC bằng parser S04 hiện có, UTF-8 1 MB; TXT không tạo mốc giả. Apply duy nhất ghi cue [ms,text] đã kiểm tra, gọi changed/sync/preview. Cues vẫn tuyệt đối theo master, blank cue ẩn lời. Tap khi phát đọc AudioContext clock (currentTime − stamp), khi pause lấy pos; không sửa audio. Markers trong editor lấy tọa độ waveform và clamp với mốc gần nhất; click marker trên timeline chính chỉ seek. Preview dòng trong editor tìm last cue tại ms; render MV cũ đọc cue qua binary search và compositor theo frame-domain. S15 không thêm schema/asset ref và giữ compatibility S14. Không đồng bộ từng chữ, AI hoặc karaoke. Khi kéo marker, độ chính xác hình học tùy chiều rộng timeline; nhập số giây .001 để tinh chỉnh.

## S14 · Visualizer V1 (TriTon/5)

`studio/visualizer.js` và `visualizer.py` dùng registry 16 style, geometry trên khung rộng chuẩn 1440. `measureAdvanced` đo 154 mức uint8: peak tuyệt đối lớn nhất của 2 kênh trong cửa sổ 0,8s hoặc FFT Hann 2048 điểm, dải log, lấy max giữa hai kênh để tránh triệt tiêu pha; đo tại từng frame. Sensitivity áp dụng khi dựng hình. Exporter nhận heights.bin theo frame đã đo từ UI, dựng primitive line/poly/circle bằng Pillow qua callback composition; canvas vẽ cùng geometry. Gradient nội suy theo primitive; glow là lớp viền alpha, không Gaussian. Alpha riêng nhân với opacity/fade lớp; vị trí và kích thước theo tỉ lệ khung. Đường cũ giữ nguyên nếu không có visualizer. TriTon/5 bắt buộc khi có visualizer; validator giới hạn kiểu/nguồn, màu hex, tham số nguyên trong miền, schema chặt; snapshot so sánh thiết kế với config. Không thêm asset ref, không đổi master. Chỉ một lớp visualizer mỗi bản thu. Chưa có beat detection, smoothing theo thời gian hoặc GPU.

## S13 · Animation V1 (TriTon/4)

`studio/animation.py` và `animation.js` định nghĩa schema {version,camera,fades,transition}, không chứa đường dẫn hay ref mới. Key tuyệt đối mili giây, zoom/x/y nguyên, nội suy theo easing của key trước; dùng thời điểm output frame (index × 1000/fps). Crop affine giữ khung phủ đầy, theo X/Y phần crop dư; không ảnh hưởng text. Fade từng lớp = opacity × min(progress in, progress out, 1), giới hạn bởi clip và thời lượng master. Dip trên hai phía đường cắt ảnh, mỗi phía tối đa nửa số frame clip, không dip ở đầu bài hoặc ảnh cuối giữ nguyên. Không thay đổi schedule S12. Preview giữ proxy S12; chỉ lấy mẫu video, áp dụng biến đổi và dip trên canvas. Renderer áp dụng biến đổi native trên nguồn đã xác minh rồi ghép lớp. TriTon/4 chặn S12 mở thiết kế mới; snapshot kiểm tra animation trùng với config export, backup/catalog dùng validator chung.

## S12 · Background Sequence V1 (TriTon/3)

`studio/background.py` kiểm tra sequence {version,clips,repeat,shade}; một clip video (ref, name, duration, in, out) hoặc 1–12 clip ảnh (ref, name, duration). Mỗi clip lấy số frame ceil(duration_ms × fps / 1000), bắt đầu ở frame ceil(layer.start × fps / 1000). End giữ cuối hoặc lặp; scale cover và crop tâm, độ tối blend. `ProjectBridge.backgroundFrame` dùng worker độc lập trả JPEG 640×360 hoặc portrait tương ứng; preview phát giảm mẫu ~5 fps, giữ frame trong cùng nguồn khi đợi decoder; seek dừng theo frame. Renderer `BackgroundReader` chạy decoder cục bộ đã whitelist demuxer/protocol, không audio, cache một frame, restart theo loop; copy và đối chiếu SHA-256 trước khi render. Cùng quy tắc thời gian JS/Python. TriTon/3 ngăn S11 bỏ qua ref của asset mới; snapshot/catalog/health/portable/backup đều nhận ref mới, dự án cũ dùng TriTon/2.

## S11 · Composition V1 (trên nền TriTon/2)

`studio/composition.js` gồm model phiên bản 1 và controller timeline. `studio/composition.py` kiểm tra nghiêm schema cố định; `studio/mv.js` tạo PNG riêng cho bìa, tiêu đề, nghệ sĩ, logo, cue; `studio/mv.py` ghép theo thứ tự đáy → đỉnh, truyền visualizer từ exporter qua callback. `composition.layers`: id ổn định, enabled, opacity nguyên 0–100, start/end mili giây, end null = hết bài. Âm thanh master không nằm trong visual stack. Background cố định dưới cùng. Mỗi lớp một clip; clip mới/asset ID, keyframe, visualizer registry, cue editor và template sẽ cần schema mới, migration và kiểm tra preview/render/backup đồng bộ. Dữ liệu S10 không có composition tiếp tục dùng type.png và đường dựng cũ. Không trực tiếp đọc đường dẫn từ project.

Mốc nền S10 `ac76f6becc99b5ec976e6d26a35f7d77d176ef38`, nhánh riêng `feature/advanced-mv-designer`.

## Bản phát triển Sprint 01

Giao diện khởi động trống và nạp tệp vào cùng một viewer. Cấu hình khôi phục độ phân giải. Worker báo trạng thái và log qua tín hiệu Qt. MoviePy 2.2.1 dựng trong thư mục tạm trước khi chuyển kết quả hoàn chỉnh sang tên MP4 riêng ở `dist/`. Gói nguồn gồm 10 tệp, không phụ thuộc WAV mặc định. Bảng dưới đây mô tả mốc khởi đầu v13.1 để đối chiếu.

## Đường chạy cần duy trì

Điểm vào là [mainwindow_v13.1.py](app-ui/mainwindow_v13.1.py). Lệnh chạy từ gốc bản sao sau khi thiết lập môi trường là `python app-ui/mainwindow_v13.1.py`. Chưa xác minh khởi động trên Windows ở mốc khởi đầu.

```mermaid
flowchart TD
    A["MainWindow · PyQt5"] --> B["WaveformViewer"]
    A --> C["RenderWorker · QThread"]
    A --> D["config_manager"]
    D --> E["ui_config.json và user_config.json"]
    C --> F["render_core/exporter_v2.py"]
    F --> G["frame_gen.py"]
    F --> H["MoviePy và FFmpeg"]
    H --> I["MP4"]
    F --> J["logger.py"]
```

| Thành phần | Hiện trạng v13.1 | Hướng xử lý v13.2 |
| --- | --- | --- |
| [Trình xem](app-ui/waveform_viewer_v13_1.py) | Đọc tệp bằng pydub, hiển thị với QPainter. Lỗi đọc có thể chuyển sang sóng mô phỏng. | Dùng trạng thái trống khi chưa chọn tệp. Khi đọc lỗi, báo nguyên nhân và chặn xuất đầu vào lỗi. |
| [Cấu hình](app-ui/config_manager.py) | Đọc [mặc định](app-ui/ui_config.json) và lưu thiết lập cá nhân. Ô chọn độ phân giải chưa phản ánh giá trị đã lưu. | Nạp mặc định, áp dụng lựa chọn hợp lệ của người dùng, sau đó khởi tạo giao diện. Kiểm tra giá trị trước khi gửi sang luồng dựng. |
| [Bộ xuất](render_core/exporter_v2.py) | Đọc âm thanh, lấy thời lượng, gọi [hàm vẽ](render_core/frame_gen.py) theo thời điểm và ghép tiếng. | Chụp bộ thông số cố định cho mỗi lượt xuất. Ghi tệp tạm riêng, đóng tài nguyên và chỉ công bố đích sau khi thành công. |
| [Nhật ký](render_core/logger.py) | Ghi vào logs và gọi hàm hiển thị trên UI. | Chuyển cập nhật widget từ luồng dựng về luồng giao diện qua tín hiệu Qt. Không đưa log cá nhân vào ZIP. |
| [Đóng gói](tools/build_zip.py) | Sao chép cả thư mục và lấy nhầm `render-core/`. | Chọn rõ tệp chạy, gồm `render_core/` và cấu hình mặc định. Kiểm tra ZIP đã giải nén ở ngoài cây mã nguồn. |

## Ba điểm dễ nhầm

1. `render_core/` có dấu gạch dưới là package đang được nhập. [render-core](render-core/exporter.py) có dấu gạch nối chỉ là khung thử. [audio-core](audio-core/io_utils.py) cũng là mã cũ. Hai tệp cũ từng có lỗi thụt lề đã sửa trong Sprint 01. Kiểm tra tham chiếu và sửa có kiểm thử trước khi cân nhắc loại bỏ.
2. [Giao diện PyQt6](src/ui/ui_main.py) và [CoreFacade](src/core/core_facade.py) là thử nghiệm tách biệt. Chưa đưa chúng vào gói v13.2. Không cần cài thêm PyQt6 cho đường chạy PyQt5.
3. [config.json](config.json) ở gốc có thông số 4K. Giao diện chính dùng `app-ui/ui_config.json` với mặc định 1080p. Ở v13.1, ô chọn độ phân giải có thể trở về 720p khi khởi động. Xác minh theo T07.

## Nhánh và dữ liệu

`dev` và `main` có hai lịch sử độc lập tại thời điểm khởi động. `stabilize/v13.2` bắt đầu từ `dev`. Kiểm tra thay đổi so với `dev`, xử lý việc tích hợp `main` riêng để tránh mất lịch sử.

Tách tệp do người dùng tạo khỏi gói chương trình. Bản xuất, bản thu, cấu hình cá nhân, chứng từ quyền sử dụng và nhật ký thuộc khu vực dữ liệu riêng. Với kho công khai, kiểm tra cả nội dung ZIP và các đường dẫn Git theo dõi. Thêm quy tắc bỏ qua tệp không làm biến mất tệp đã được Git theo dõi.

Xem [backlog](BACKLOG.md) và [kế hoạch kiểm thử](TEST_PLAN.md) để đối chiếu từng thay đổi.
