# Hướng dẫn làm việc trong TriTon_MS2026

Áp dụng cho toàn bộ cây mã nguồn. Đọc [đặc tả](PROJECT_MASTER_SPEC.md), [kiến trúc](ARCHITECTURE.md) và mục liên quan trong [backlog](BACKLOG.md) trước khi sửa.

## Xác định phạm vi

- Kiểm tra nhánh, commit hiện tại và thay đổi chưa lưu của người dùng. Giữ nguyên phần việc ngoài phạm vi.
- Trong đợt v13.2, nhánh làm việc là `stabilize/v13.2`. Mốc đối chiếu là `eb2f993a3e892dad1d1d1b4dfb72f9a9c91a0385`. Dùng nhánh mới từ mốc này khi cần thử phục hồi. Tránh đặt lại nhánh đang làm và tránh ghi đè lịch sử.
- Nếu xử lý lỗi, ghi cách tái hiện, bổ sung kiểm thử và kiểm tra lại sau khi sửa. Tách việc sửa lỗi khỏi việc đổi kiến trúc hoặc bổ sung tính năng.
- Chỉ cập nhật trạng thái công việc đã có kết quả. Ghi rõ giới hạn của môi trường kiểm thử.

## Quy ước triển khai

- Duy trì giao diện `app-ui/mainwindow_v13.1.py` và package `render_core` trong đợt này. Giữ các thử nghiệm `src/` và `render-core/` tách khỏi gói chạy.
- Dùng `pathlib` cho đường dẫn, UTF-8 cho văn bản và thử với tên tệp tiếng Việt có khoảng trắng. Không phụ thuộc vào đường dẫn tuyệt đối trên máy phát triển.
- Gửi tiến độ và lỗi qua tín hiệu Qt. Cập nhật widget trên luồng giao diện. Khi lỗi, đóng tài nguyên và chỉ dọn tệp tạm do lượt chạy hiện tại tạo ra.
- Không tự ghi đè bản xuất. Giữ tệp thử, thông tin cá nhân, dữ liệu chưa phát hành và thông tin truy cập ra ngoài commit và ZIP. Chỉ dùng tài sản thử đã được phép sử dụng.

## Kiểm tra trước khi bàn giao

Chạy trong bản sao dùng riêng cho kiểm thử. [Script đóng gói](tools/build_zip.py) dùng danh sách tệp cho phép. Khi bổ sung thành phần chạy, cập nhật cả danh sách và test kiểm tra gói.

```sh
python -m compileall -q app-ui audio-core render-core render_core src tests tools
python tools/run_tests.py
python tools/build_zip.py
```

Kiểm tra số test thực chạy. Đối chiếu ZIP ngoài cây mã nguồn theo [TEST_PLAN.md](TEST_PLAN.md). Báo rõ các phép thử chưa chạy. Với thay đổi chỉ liên quan tài liệu, kiểm tra liên kết tương đối, tham chiếu mã công việc và danh sách tệp thay đổi.

Khi bàn giao, nêu tệp đã sửa, kết quả kiểm tra, rủi ro còn lại và cách quay về mốc trước đó. Cập nhật [nhật ký](CHANGELOG.md) khi hành vi ứng dụng thay đổi.
