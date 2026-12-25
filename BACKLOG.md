# Backlog | TriTon Music Studio 2026

## Nhánh thử Sprint 18

- P0: Encoder policy, High bitrate, preflight/probe A/V, telemetry, waveform block cache, exact consecutive-frame cache và Windows artifact. Kiểm thử matrix/long/EXE 4K/hồi quy.
- P0 còn mở: nghiệm thu Windows vật lý, GPU driver thực tế, 4K 4–5 phút có nền video thực và lyric thật; đo latency đầu/giữa/cuối bằng bản thu được phép. Chốt chất lượng thẩm mỹ/hiệu suất, báo lỗi có phiên bản và cấu hình máy.
- P1: GPU compositing, tiếp tục tối ưu background/video/FFT, quality profile lưu theo dự án, backup template global, batch diagnostics & memory profiling. Nghiệm thu trước khi merge stable.


## Nhánh thử Sprint 17

- P0: 8 template, preview 3 tỷ lệ, apply bảo toàn nguồn và lyric/timeline; Brand Kit hai màu, lưu/nhập/xuất mẫu và strict schema. Test UI, persistence, native branded MP4.
- P1: S18 benchmark render dài, 4K/GPU/CPU, đồng bộ và nghiệm thu Windows máy thật; sau đó mở rộng template assets, đa brand kit và backup mẫu.


## Nhánh thử Sprint 16

- **P0 · S16** Typography Studio, 6 preset, 20 motion, schema mới, native parity và hồi quy. Nghiệm thu Windows vật lý/mẫu bài thật còn mở.
- **P1 · S17** MV templates và branding, áp dụng bundle background/visualizer/typography/layout có thể tái sử dụng.
- **P1 · S18** Benchmark MV 4–5 phút, 4K và sync, tối ưu render/preview, nghiệm thu.
- **P2** Font tùy chọn có kiểm tra license, ngắt dòng, tracking đa ngôn ngữ, animation từng từ/ký tự và exit motion.

## Nhánh thử Sprint 15

- **P0 · S15** Lyrics Studio: LRC/TXT, text paste, tap, vị trí waveform, chỉnh mốc, shift, undo, draft/Apply, cue markers và kiểm tra MP4. Chờ nghiệm thu bài thu thật và Windows vật lý.
- **P1 · S16** Typography, hệ thống 20 animation chữ, preview/output parity.
- **P1 · S17–S18** Templates/branding, benchmark 4K và MV dài; nghiệm thu đồng bộ lời theo nguồn đã cấp phép.
- **P2** Zoom timeline lyric, đồng bộ từng từ/karaoke, căn giọng tự động, export LRC độc lập, nhiều lớp chữ.

## Nhánh thử Sprint 14

- **P0 · S14** 16 kiểu hình học, 4 nhóm, inspector, preview, native export, TriTon/5 và hồi quy. Nghiệm thu Windows vật lý với bài thu được phép sử dụng còn mở.
- **P1 · S15** Lyric editor, import LRC, tap sync, sửa hàng loạt và preview theo thời gian.
- **P1 · S16–18** Typography/20 text animations, template, benchmark dài và 4K, đo đồng bộ, kiểm tra stereo/tần số với nguồn thực, tối ưu visualizer và cache FFT.
- **P2** Nhiều lớp visualizer, beat detection, smoothing, glow nâng cao/GPU.

## Nhánh thử Sprint 13

- **P0 · S13** Keyframe nền Zoom/Pan X/Y, 3 nội suy, 4 preset, marker, fade từng lớp, dip đen/trắng cho slideshow, TriTon/4 và hồi quy.
- **P1** Bổ sung crossfade chồng nguồn, timeline nhiều clip ảnh/video, keyframe transform cho lớp khác, đồ thị easing, undo/redo. Chưa cam kết production.
- **P1 · S14** Registry 16 visualizer theo thể loại, điều chỉnh màu/độ nhạy và đối chiếu preview/output.

## Nhánh thử Sprint 12

- **P0 · S12** Video nền trim/loop/hold, slideshow ảnh, mức tối, preview, export và lưu ref nguồn trong TriTon/3. Chờ kiểm thử Windows vật lý.
- **P1 · S13** Animation/keyframes/transitions và mở rộng loại clip nguồn hỗn hợp; nâng tốc preview.
- **P1 · S14–S18** Visualizer, lyric, typography, templates, tích hợp render dài.

## Nhánh thử Sprint 11

- **P0 · S11** Nền tảng composition: 7 lớp + master, track timing/alpha/order, kéo clip và chữ, inspector, live preview, lưu/xuất/khôi phục. Chờ nghiệm thu Windows vật lý.
- **P1 · S12** Ảnh/video/slideshow, chọn nguồn, trim, loop; schema clip nhiều nguồn và tham chiếu nội dung trong kho.
- **P1 · S13–S16** Keyframe và hiệu ứng, 16 visualizer, lyric/tap sync và 20 text animation. Mỗi sprint có kiểm thử preview/render.
- **P1 · S17–S18** Templates/branding, render parity Full HD/2K/4K, kiểm tra MV 4–5 phút trên Windows; sau đó mới nghiệm thu V2.0.
- Hoãn tự động sao lưu và dọn kho; các chức năng S10 tiếp tục giữ nguyên.

## Nhánh thử Sprint 10

- MS-06 đã có kiểm tra mã nội dung, chỉ ra dự án bị ảnh hưởng, tìm lại từ tệp hoặc thư mục, xem trước, chọn lọc, kiểm tra lại và phục hồi nguồn. MP4 được liên kết lại theo hồ sơ. Bản hỏng được giữ riêng.
- MS-10 đã thống kê dung lượng nguồn theo dự án, phần dùng chung, video và tệp chưa dùng. S10 giữ lại các tệp này. Kiểm tra lỗi nháp và bản dựng trước khi xác định tham chiếu.
- **P1 · MS-10** Thử với ổ rời thật và thư viện lớn trên hai máy Windows. Tiếp theo, ưu tiên giải phóng dung lượng có xem trước, hoàn tác và đối chiếu tham chiếu lần cuối.
- **P1 · MS-10** Lập lịch sao lưu theo kho, lưu kết quả lần gần nhất và cảnh báo khi hết chỗ.
- **P2 · MS-05, MS-09** Đối chiếu thủ công các bản mã hóa khác nhau và liên kết video nhập rời với mã bài sau khi người dùng xác nhận.

## Nhánh thử Sprint 09

- MS-05, MS-06 đã có Toàn kho, tìm không dấu theo dự án và mã, đối chiếu tên và tệp, quản lý phiên bản, chọn bản chính trong từng dự án và nhập nhiều tệp sau khi xem trước.
- MS-08, MS-09 đã nối mã bài và bản thu với lượt xuất, bản dựng đã giữ và lịch sử từng kênh. Các MP4 nhập rời chưa có mã bài được giữ riêng.
- **P1 · MS-06** Ưu tiên liên kết lại nguồn bị thiếu. Hiển thị nháp bị ảnh hưởng, xem trước đối chiếu mã tệp, kiểm tra thành công trước khi phục hồi và bảo toàn lịch sử.
- **P1 · MS-10** Đo dung lượng theo kho, thử trên hai máy Windows với thư viện lớn và ổ rời, kiểm tra tệp nguồn thực tế và bản sao trước khi dọn dữ liệu.
- **P2 · MS-05, MS-09** Bổ sung đối chiếu thủ công các bản mã hóa khác nhau, liên kết video nhập rời với bài sau khi xác nhận và ghi nhật ký chỉnh sửa.

## Nhánh thử Sprint 08

- MS-10 đã có sao lưu kho đang mở, tùy chọn kèm video, kiểm tra trước khi phục hồi, phục hồi vào kho riêng và chuyển qua lại. Phép thử đã tách hồ sơ nguồn khỏi hồ sơ đích chỉ nhận tệp .tritonbak. Vẫn cần nghiệm thu trên hai máy Windows vật lý với dữ liệu lớn và ổ rời.
- MS-10 còn thiếu lập lịch sao lưu và quản lý dung lượng theo từng kho. Chưa hỗ trợ gộp kho hoặc mã hóa tệp.
- Phần tìm trên nhiều dự án và xem trước khi nhập được tiếp tục ở Sprint 09.

## Nhánh thử Sprint 07

- MS-11 đã có ghi nhận thủ công lượt xem 48 giờ, 7 ngày, 28 ngày cho liên kết đã đăng, danh sách đến hạn, so sánh cùng định dạng, xếp hạng bài đăng và bài hát, mục tiêu từng kênh và Excel. Chưa đồng bộ nền tảng. Cần thử dữ liệu kênh thực, xử lý URL rút gọn và lưu lịch sử điều chỉnh số liệu.
- Ưu tiên tiếp theo là MS-10. Sao lưu và khôi phục toàn bộ nháp, lịch sử, lịch đăng, số liệu và mục tiêu từ cùng một thời điểm. Cần kiểm tra toàn vẹn trước khi khôi phục vào kho riêng và thử trên máy thứ hai. Hiện .triton chỉ mang từng dự án.

## Nhánh thử Sprint 06

- MS-07 và MS-09 đã có lịch cục bộ theo MP4 và kênh, nội dung bài đăng, kiểm tra tệp theo SHA-256, trạng thái duyệt, lịch sử thay đổi và URL do người dùng nhập. Chưa có đồng bộ hay đăng tự động.
- MS-10 còn thiếu chuyển kho lịch và toàn bộ lịch sử sang máy mới bằng giao diện. Tệp .triton hiện chỉ mang dự án dựng.
- MS-11 tiếp theo có thể ghi số liệu thật theo bài đã đăng vào ngày 7 và 28. Cần phân biệt số 0 và ô chưa có dữ liệu.

## Nhánh thử Sprint 05

- MS-08 đã có tùy chọn giữ bản dựng cục bộ, truy ngược phiên bản nguồn và mở lại đúng thiết kế từng tỷ lệ thành dự án riêng. Các lần xuất S04 chỉ có thông tin lịch sử.
- MS-07 và MS-09 còn thiếu việc liên kết quyết định duyệt cụ thể với từng MP4 và kênh phát hành. Bản sao xuất phát từ trạng thái nháp, quyền chưa xác nhận.
- MS-10 cần thêm kiểm tra thư viện lớn, thời gian mở ứng dụng và chuyển máy. Có thể lưu bản sao đang mở thành tệp .triton.

## Nhánh thử Sprint 04

- MS-08 đã có xuất nhiều tỷ lệ từ một nguồn, bố cục chữ độc lập và lịch sử MP4 cục bộ. Còn thiếu lưu ảnh chụp cấu hình bất biến để dựng lại từng lần xuất.
- MS-12 đã có nhập LRC/TXT, chữ ghi vào hình theo dòng, mẫu và chuyển động. Chưa căn tự động theo giọng hát hoặc tô màu theo từng từ.
- Ưu tiên kiểm tra tốc độ dựng bài dài, khả năng đọc trên màn hình nhỏ và đồng bộ với bản thu được phép sử dụng. Xem [hướng dẫn S04](tools/HUONG_DAN.txt).

## Mốc Sprint 03

Thử nghiệm riêng trên `sprint03/projects`. Xem [hướng dẫn sử dụng](tools/HUONG_DAN.txt). Các mốc ổn định v13.2 bên dưới giữ phạm vi riêng.

| Nhóm | Đã triển khai trong S03 | Phần cần làm tiếp |
| --- | --- | --- |
| MS-05, MS-06 | Tìm kiếm trong dự án, mã ổn định, nhiều phiên bản, bản chính và ảnh | Tìm trên nhiều dự án, nhập hàng loạt có đối chiếu trùng |
| MS-07, MS-09 | Trạng thái quyền, duyệt và đăng thủ công cho từng bản thu trên hai kênh | Lưu lịch sử từng lần duyệt gắn với MP4 và lịch phát hành |
| MS-08 | Ba tỷ lệ, cài đặt theo bản thu và xuất loạt | Nhiều cấu hình cho cùng một bản thu, nhật ký truy ngược từng MP4 |
| MS-10 | Tệp di động có bản sao nguồn, tự lưu và phục hồi cục bộ | Thử chuyển dự án dung lượng lớn giữa hai máy Windows |

**Tiếp theo đối với v13.2** · Đối chiếu CI và kiểm tra đồng bộ riêng cho đường chạy v13.2. Xem [nhật ký](CHANGELOG.md) để biết phạm vi đã thử trên Linux. Các mã MS-01 đến MS-12 giữ nguyên ý nghĩa giữa các đợt. Các mục có hậu tố là việc nhỏ thuộc cùng mã.

## P0 · v13.2

Hoàn thành khi có cả thay đổi và bằng chứng kiểm tra theo [kế hoạch](TEST_PLAN.md). Bảng này là danh sách công việc nội bộ của dự án. Chưa tạo GitHub Issues.

| Mã | Trạng thái | Công việc và kết quả cần có | Sau | Kiểm tra |
| --- | --- | --- | --- | --- |
| MS-01a | Đã làm | Ghi lại commit gốc, tạo nhánh khôi phục và nhánh làm việc. Xác nhận 32 tệp gốc giữ nguyên. | — | Đối chiếu cây Git |
| MS-01b | Đã làm | Chỉ định đường chạy PyQt5, phạm vi và điều kiện nghiệm thu trong bảy tài liệu. | 01a | Liên kết và mã yêu cầu |
| MS-03a | Đã làm | Thay test luôn đúng bằng unittest kiểm tra ZIP tạo từ bản sao tạm. Ghi nhận lỗi thiếu package trước khi sửa. | 01b | T02, T03 |
| MS-02 | Đã loại khỏi ZIP, chưa rõ quyền tệp gốc | Xử lý trường hợp không có WAV mẫu. Loại dữ liệu cá nhân, log, cache và mẫu chưa xác nhận quyền khỏi ZIP. Kiểm tra riêng nguồn tệp đã có trong Git. | 01b | T04, T12 |
| MS-03b | Đạt trên Linux | Sửa hai lỗi thụt lề, kiểm tra phần mở rộng tệp và sửa danh sách đóng gói. Có đủ bộ xuất, hàm vẽ, logger và cấu hình. | 03a, 02 | T01–T04 |
| MS-03c | Đạt trên Linux | Kiểm tra tương thích MoviePy với cách import hiện tại, khóa bộ thư viện đã thử. Ghi cách cài FFmpeg và chạy từ ZIP trong README. | 03b | T04, T08 |
| MS-03d | Chờ xác minh Windows | Bổ sung CI cho nhánh ổn định và PR về dev. CI phải dừng khi 0 test, lỗi biên dịch hoặc thiếu tệp. Kiểm tra ZIP trước khi tải artifact lên. | 03b, 03c | T01–T04, T12 |
| MS-04a | Đã thử một phần | Khắc phục khung xem trùng, đầu vào lỗi, lựa chọn Spectrum và cấu hình không được khôi phục. | 01b | T05–T07 |
| MS-04b | Chưa đo đồng bộ | Đặt tên riêng, tránh ghi đè, xử lý lỗi và giải phóng tài nguyên. Kiểm chứng đồng bộ trên cả bốn độ phân giải. | 03c, 04a | T08–T11 |
| MS-01c | Mở | Chạy nghiệm thu Windows, cập nhật README và nhật ký, ghi bằng chứng đúng commit. Xem xét riêng cách tích hợp hai lịch sử Git. | 03d, 04b | T01–T12 |

## Sau v13.2

| Mã | Ưu tiên | Kết quả nghiệm thu đề xuất |
| --- | --- | --- |
| MS-05 | P1 | Tạo và tìm bài hát theo tên tiếng Việt, nghệ sĩ, trạng thái và mã ổn định. Hỗ trợ hai bài trùng tên. |
| MS-06 | P1 | Gắn hai bản thu và ảnh bìa vào cùng bài, chọn master, liên kết lại tệp sau khi đổi ổ đĩa. |
| MS-07 | P1 | Theo dõi quyền theo kênh, lưu quyết định duyệt theo bản xuất, yêu cầu duyệt lại khi đổi nội dung. |
| MS-08 | P1 | Xuất riêng 16:9 và 4:5 từ cùng master, truy lại được nguồn và từng lần xuất. |
| MS-09 | P1 | Soạn tiêu đề, mô tả và lịch riêng cho từng kênh. Lưu trạng thái và URL bài đăng thủ công. |
| MS-10 | P1 | Phục hồi dự án ở vị trí khác, kiểm tra đủ tệp và lịch sử trước khi nhập hàng loạt. |
| MS-11 | P2 | So sánh số liệu sau 7 và 28 ngày theo từng bài đăng, phân biệt 0 và thiếu dữ liệu. |
| MS-12 | P2 | Chọn tính năng dựng tiếp theo sau đợt thử, đánh giá Spectrum, phụ đề LRC hoặc video dọc. |

Xem [lộ trình](ROADMAP.md) để biết thứ tự triển khai dự kiến.
