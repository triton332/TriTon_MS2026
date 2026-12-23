## Sprint 02 · Windows preview

Nhánh này có hai điểm khởi động. Bản tích hợp mới dùng giao diện tiếng Việt trong [studio](studio), trình phát, sửa tiêu đề và xuất video bằng FFmpeg. Xem [hướng dẫn cho Windows](tools/HUONG_DAN.txt). Giữ FFmpeg và FFprobe trên PATH.

```powershell
py -3.10 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-preview.txt
.\.venv\Scripts\python.exe tools\windows_preview.py
```

[Workflow Windows](.github/workflows/windows_preview.yml) tạo gói EXE riêng, thử từ thư mục tạm và chỉ tải gói lên khi xuất thành công. Bản ZIP mã nguồn cũ và các lệnh dưới đây vẫn áp dụng cho giao diện v13.2-dev.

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
