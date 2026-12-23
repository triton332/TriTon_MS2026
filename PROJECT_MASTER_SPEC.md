# TriTon Music Studio 2026 | Đặc tả v13.2

**Trạng thái** · Đang chuẩn bị phát triển, chưa phát hành. Mốc khởi động ngày 23/12/2026.

Mục tiêu là giúp người dựng video mở một tệp âm thanh trên Windows, xem dạng sóng hoặc phổ tần, chọn thông số và xuất video MP4 có tiếng. Sau mỗi lần xuất, người dùng cần biết đã dùng tệp nào, video ở đâu và lỗi nào cần xử lý nếu có.

## Bắt đầu từ đâu

| Nhu cầu | Tài liệu |
| --- | --- |
| Chọn việc đầu tiên và xem điều kiện hoàn thành | [Backlog](BACKLOG.md) |
| Hiểu đường chạy và các mô-đun trùng tên | [Kiến trúc](ARCHITECTURE.md) |
| Tái hiện lỗi và nghiệm thu bản dựng | [Kế hoạch kiểm thử](TEST_PLAN.md) |
| Xem các giai đoạn tiếp theo | [Lộ trình](ROADMAP.md) |
| Xem thay đổi đã thực hiện | [Nhật ký](CHANGELOG.md) |
| Làm việc với trợ lý lập trình | [Hướng dẫn dự án](AGENTS.md) |

## Kết quả người dùng cần đạt

| Mã | Yêu cầu của v13.2 | Kiểm thử |
| --- | --- | --- |
| R1 | Cài được từ ZIP nguồn trong môi trường Windows sạch theo README. Ứng dụng khởi động cả khi không có âm thanh mẫu. | T01–T04 |
| R2 | Mở được WAV, MP3 và FLAC hợp lệ. Đổi tệp chỉ còn một khung xem. Tệp hỏng có thông báo rõ ràng. | T05 |
| R3 | Xem được Waveform và Spectrum. Ghi rõ rằng video v13.2 xuất dạng sóng. | T06 |
| R4 | Lưu và khôi phục chủ đề, độ phân giải, fps, bitrate và cửa sổ thời gian. | T07 |
| R5 | Xuất MP4 ngang có hình và tiếng ở bốn độ phân giải, kiểm tra đồng bộ đầu và cuối. | T08–T09 |
| R6 | Mỗi lần xuất có đích riêng. Lỗi ghi hoặc lỗi bộ mã hóa không phá bản cũ. Giao diện báo lỗi và cho phép thử lại. | T10–T11 |
| R7 | Gói chia sẻ chỉ chứa thành phần cần cho ứng dụng. CI phải phát hiện lỗi cú pháp, thiếu mô-đun và bộ kiểm thử rỗng. | T01–T04, T12 |

## Giới hạn của đợt này

Giữ PyQt5 và đường xuất hiện có trong `render_core/`. Gói mục tiêu là ZIP mã nguồn có hướng dẫn thiết lập Python và FFmpeg. Bộ cài EXE độc lập, xuất Spectrum, karaoke, danh mục ca khúc, AI và đăng tự động nằm ngoài v13.2. Giữ khả năng chọn OGG hiện có để kiểm tra hồi quy nếu có mẫu hợp lệ.

## Điều kiện gọi là Stable

Hoàn thành P0 và lưu kết quả T01–T12 gắn với cùng commit ứng viên phát hành. Ghi phiên bản Windows, Python, thư viện, FFmpeg và cấu hình máy đã kiểm tra 4K. Mục chưa chạy phải ghi rõ lý do và giữ trạng thái chưa nghiệm thu. Gắn nhãn phát hành là bước riêng sau khi có kết quả.

## Điểm khôi phục

Nhánh `backup/v13.1` đánh dấu [commit gốc của đợt ổn định](https://github.com/triton332/TriTon_MS2026/commit/eb2f993a3e892dad1d1d1b4dfb72f9a9c91a0385). Dùng mã commit cố định khi cần đối chiếu. Nhánh này ở cùng kho GitHub và không thay thế bản sao lưu ngoài hệ thống.
