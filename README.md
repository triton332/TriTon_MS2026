# TriTon Music Studio 2026 · Sprint 07

Bản thử Windows chạy ngoại tuyến trên nhánh `sprint07/analytics`. Xem [hướng dẫn tiếng Việt](tools/HUONG_DAN.txt). Tệp `.triton` chứa bản thu gốc, hình ảnh và thông tin riêng của dự án. Không đưa các tệp đó vào Git. Chỉ mở dự án từ nguồn tin cậy.

## Chạy bản thử từ mã nguồn

Cần Python 3.10 x64. Cài FFmpeg và FFprobe trong PATH để xuất MP4.

```powershell
py -3.10 -m venv .venv
$py = ".\.venv\Scripts\python.exe"
& $py -m pip install -r requirements-preview.txt
& $py tools/run_tests.py
& $py tools/windows_preview.py
```

- **Dự án** mở, đặt tên và khôi phục bản nháp. **Lưu** tạo bản di động. **Lưu cấu hình** ở cột phải chỉ lưu thiết lập mặc định.
- **Hồ sơ & bản thu** quản lý phiên bản, bản chính và tình trạng quyền, duyệt, đăng trên YouTube và Facebook. Đây là ghi nhận thủ công.
- **Ảnh & logo** và tỷ lệ 16:9, 4:5, 9:16 áp dụng cho bản đang chọn. **Xuất loạt** dựng tuần tự, có thể hủy và xem kết quả từng bản.

## Theo dõi hiệu quả sau phát hành

1. Đóng S06 trước khi chạy S07. Hai bản dùng chung kho cục bộ, bao gồm bản nháp và lịch sử. Nên sao lưu cả thư mục dữ liệu và giữ riêng các MP4 trước khi thử.
2. Vào **Thống kê**. Bài có lần xác nhận **Đã đăng** trong Phát hành sẽ xuất hiện tự động. Chọn **Ghi tiếp** để đến mốc còn thiếu lâu nhất trên cả hai kênh. Kiểm tra giờ đăng thực tế theo giờ Việt Nam và nhập lượt xem lũy kế sau 48 giờ, 7 ngày, 28 ngày. Chưa biết thì để trống. Ứng dụng không tự lấy số từ mạng.
3. Chọn định dạng và mốc để so sánh trung bình mỗi bài đã đo giữa hai kênh. Chọn thẻ kênh để xem bài đăng, hạn ghi số hoặc xếp hạng theo mã bài hát. Video thêm từ máy chỉ tham gia xếp hạng bài đăng. Mỗi URL giống hệt nhau trên một kênh được tính một lần, kể cả khi đã duyệt lại. Tránh dùng nhiều URL chia sẻ cho cùng một bài.
4. Dòng dưới mỗi thẻ kênh cho phép đặt và cập nhật mục tiêu người đăng ký hoặc người theo dõi. **Xuất Excel** ghi toàn bộ kênh, định dạng và mốc thành bốn trang tính. Báo cáo là bản chụp tại lúc xuất. Chọn tên mới để bảo toàn tệp cũ. Xem [hướng dẫn mục 30–35](tools/HUONG_DAN.txt).

## Phát hành theo từng MP4

1. Vào **Phát hành**. Chọn video đã xuất hoặc **Thêm MP4** từ máy. Mỗi MP4 có hai hồ sơ độc lập cho YouTube và Facebook, tách khỏi hồ sơ bản thu.
2. Chọn định dạng và thể loại để gợi ý tiêu đề. Soạn mô tả hoặc caption và hashtag. Lịch hiển thị theo giờ Việt Nam. **Sao chép** chỉ đưa phần công khai vào clipboard.
3. **Chuyển chờ duyệt** rồi kiểm tra quyền, căn cứ và khai báo AI trước khi **Duyệt**. Lưu nội dung đã thay đổi để duyệt lại. Sau khi tự đăng, nhập URL đúng kênh để xác nhận. Lịch trên máy không gọi API hay đăng bài.
4. **Chọn lại tệp** liên kết lại MP4 đã di chuyển khi SHA-256 trùng. Nếu tệp đã đổi, dùng **Thêm MP4** để tạo hồ sơ mới. Lịch sử duyệt và nội dung lưu trong SQLite riêng trên máy, không đi theo .triton. Xem [hướng dẫn mục 22–29](tools/HUONG_DAN.txt).

## Biên tập MV

- **Thiết kế** có bốn mẫu theo thể loại và mẫu nguyên bản. Chọn mẫu trước, rồi kéo chữ và chỉnh phông, cỡ hoặc màu theo từng tỷ lệ. Nền và logo có tùy chọn chuyển động.
- **Lời & phụ đề** nhập LRC theo dòng hoặc chia đều thời gian cho văn bản TXT. Kiểm tra mốc trước khi xuất. Phụ đề được ghi vào hình.
- **Xuất loạt** cho phép chọn một bản thu và nhiều tỷ lệ cùng lượt. **Lịch sử** lưu trên máy sau khi FFprobe kiểm tra đầu ra. Không đưa tệp dự án, lời, bản thu hay cơ sở dữ liệu lịch sử vào Git.
- S07 dùng TriTon/2 và đọc được tệp .triton của S03 đến S06. Hãy lưu thành tệp mới để giữ khả năng quay lại S03.

## Dựng lại từ lịch sử

1. Đánh dấu **Giữ bản dựng trên máy** khi xuất lẻ hoặc xuất loạt. Mặc định tắt. Mỗi video thành công có một bộ thông số riêng nếu đã chọn giữ.
2. Trong **Lịch sử**, bật **Chỉ hiện bản dựng đã giữ**, chọn **Mở bản sao**. Dự án hiện tại được lưu nháp trước. Dự án mới chứa một bản thu với đúng tỷ lệ, hình, chữ, hiệu ứng, lời và thiết lập đã xuất. Quyền, trạng thái duyệt và URL cần xác nhận lại.
3. **Ctrl+S** lưu dự án di động. **Chi tiết → Bỏ bản dựng** yêu cầu xác nhận. Video, dòng lịch sử và dự án đã mở vẫn còn.

Dữ liệu chung của S06 và S07 nằm tại `%LOCALAPPDATA%\TriTonStudioS06`. Bản dựng đã giữ bao gồm cả lời trong SQLite và tham chiếu đến tệp nguồn dùng chung trên máy. Dữ liệu không mã hóa. Xem [chi tiết lưu trữ](tools/HUONG_DAN.txt) trước khi dọn máy.

## Kiểm tra và khôi phục

[Workflow Windows](.github/workflows/windows_preview.yml) chạy test, đóng gói EXE rồi mở bản sao ở thư mục khác. Phép kiểm tra tích hợp tạo hai phiên bản từ WAV im lặng, thử phục hồi nháp, mở tệp di động, xuất loạt dọc rồi xuất ngang. Hồ sơ riêng TriTonStudioS07-test kiểm tra cả việc ghi số liệu và tạo Excel. Không đưa dữ liệu thử vào gói tải xuống.

[Bộ kiểm tra MP4](tools/verify_mv.py) giải mã từng khung để kiểm tra mốc bật và tắt phụ đề trên ba tỷ lệ, đối chiếu lịch sử và tệp dự án. Để quay lại [S06](https://github.com/triton332/TriTon_MS2026/tree/c53c474c1681520a3e15925a6547c5367ea22454), đóng S07 rồi mở ứng dụng S06. S06 bỏ qua hai bảng thống kê bổ sung. Các thay đổi dự án và lịch phát hành vẫn dùng chung.

## Hướng dẫn cũ dành cho v13.2

# TriTon Music Studio 2026 | v13.2-dev

Ứng dụng desktop PyQt5 xem dạng sóng và phổ tần, xuất video dạng sóng MP4 ngang. Bản phát triển đang kiểm tra trên Windows. Tệp chạy vẫn mang tên v13.1 để tương thích với các lệnh khởi động hiện có.

## Chạy từ ZIP nguồn trên Windows

1. Giải nén gói do script dựng vào thư mục có quyền ghi, ví dụ `Documents\TriTonStudio`. ZIP gồm mã nguồn và danh sách thư viện. Chuẩn bị Python 3.10 x64 với Python Launcher.
2. Cài FFmpeg có cả ffprobe, bộ mã hóa libx264 và AAC. Có thể dùng lệnh PowerShell `winget install --id Gyan.FFmpeg --exact` nếu máy có WinGet. Mở lại PowerShell sau khi cài và chuyển đến thư mục chứa `requirements.txt`.
3. Chạy các lệnh sau trong PowerShell. Nếu lệnh kiểm tra báo lỗi, xử lý lỗi trước khi chạy ứng dụng.

```powershell
py -3.10 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
ffmpeg -version
ffprobe -version
$env:FFMPEG_BINARY = "ffmpeg"
.\.venv\Scripts\python.exe app-ui\mainwindow_v13.1.py
```

4. Chọn **Choose Audio** để mở WAV, MP3 hoặc FLAC được phép sử dụng. Khi chưa chọn tệp, nút xuất bị khóa. **Spectrum** chỉ dùng để xem trước.
5. Chọn độ phân giải và bấm **Render Waveform**. Mỗi lần thành công tạo tệp riêng trong `dist/`. Xem đường dẫn trong khung nhật ký. Chờ dựng xong trước khi đóng cửa sổ.

Cấu hình riêng ở `app-ui/user_config.json`, nhật ký ở `logs/render_log.txt` tính từ thư mục làm việc. Không chia sẻ cả thư mục đã chạy ứng dụng. ZIP nguồn không kèm âm nhạc hoặc môi trường Python.

## Kiểm tra khi phát triển từ repository

Chạy từ gốc nhánh `stabilize/v13.2` sau khi cài đặt như trên. Các công cụ và test chỉ có trong repository.

```powershell
$python = ".\.venv\Scripts\python.exe"
& $python -m compileall -q app-ui audio-core render-core render_core src tests tools
& $python tools\run_tests.py
& $python tools\build_zip.py
$zip = Get-ChildItem dist\studio-2026_*.zip | Sort-Object LastWriteTime -Descending | Select-Object -First 1
& $python tools\verify_zip.py $zip.FullName
```

Công cụ giải nén vào thư mục tạm và mở Qt ở chế độ không màn hình. Nó kiểm tra nhập tệp, khôi phục độ phân giải, xuất 720p30 bằng dữ liệu im lặng, giả lập lỗi ghi và thử lại. Việc kiểm tra đồng bộ với âm thanh thật cần dữ liệu thử riêng.

Nếu gặp lỗi `moviepy.editor`, kiểm tra đúng phiên bản mã nguồn và môi trường. Nhánh này sử dụng MoviePy 2.2.1 với `from moviepy import ...`. Nếu ứng dụng mở được WAV nhưng lỗi MP3, kiểm tra cả `ffmpeg` và `ffprobe` trong PATH.
