# Kế hoạch kiểm thử v13.2

## S18 · Render quality / V2.0 RC

- Unit: target bitrate/AAC, policy invalid, GPU probe fake success/fallback, stream count/time/fps/format/audio channel mismatch, exact frame key/cue/alpha/motion. JS 2.800 range comparisons trên mảng số (không phải âm nhạc), hủy, quality target.
- `python tools/benchmark_render.py --matrix --long --output benchmark-s18.json`: 9 case .55s FHD/2K/4K × 3 tỷ lệ (24/30/60 fps theo tỷ lệ), Auto 720p, 4K 3s dynamic (geometry levels minh họa, im lặng), FHD 240s 30fps. FFprobe, colored cue pixels đầu/nửa sau, metrics native. Actual template 4K trong EXE profile độc lập. Không suy diễn performance bài nhạc thật từ fixture.
- Hồi quy packaged EXE cả 3 tỷ lệ, restore sạch, S13–17. Windows CI upload app và benchmark JSON. Tất cả chỉ là QA kỹ thuật, chưa stable.
- Anh thử trên Windows: CPU & Auto, 1080p/2K/4K, 3 tỷ lệ, bài có quyền 4–5 phút, ảnh & video nền, template, visualizer và lyric thật. Đo cue đầu/giữa/cuối, kích thước tệp, thời gian xuất, GPU/driver/CPU/RAM, thử hủy, lỗi đích, mở lại lịch sử. Báo PASS/FAIL theo từng case trước release.


## S17 · Template Library

- Unit: roundtrip save/reload/delete/import/export, từ chối trùng, invalid content/range/oversize, không ghi đè và không đổi store khi nhập lỗi; giới hạn 48.
- Qt self-test: validate 8 mẫu, chọn EDM, phối màu, apply, kiểm cues/sequence/composition/animation/media, giữ aspect/res/fps/rate, movieConfig ba tỷ lệ, lưu/đọc/xuất/nhập/xóa template Unicode. Khôi phục fixture trước regression S16. 
- Profile riêng --template-test: xuất MP4 1 giây PCM im lặng, kiểm snapshot TriTon/6, layout, lyric, màu magenta/cyan title/viz, stream H.264/AAC 1280×720 30 frames. Không dùng nguồn nhạc cụ thể.
- Kiểm hồi quy S16 và clean backup như trước. Còn mở: máy Windows vật lý, bài thật, 4K dài, preview mẫu không phản ánh toàn bộ media, thư viện template không nằm trong backup kho.


## S16 · Typography Studio

- Schema/anchor, TriTon/6, snapshot mismatch, short cue, blank cue và layer transform pixel native. 20 motion × 6 progress × 3 strength = 360 phép đối chiếu JS/Python.
- GUI self-test duyệt 6 preset và 20 kiểu, áp dụng/xóa layer title, caption; lưu artist Slide Left magenta, mở lại modal và draft. MP4 landscape snapshot /6 và kiểm tra chuyển động chữ thực; portrait giữ S15.
- UI screenshot, sample motion không nhạc, 3 tỷ lệ, ảnh/chữ có dấu. Backup/restore sạch và đọc dự án S15. Chưa nghiệm thu thẩm mỹ bài thật, latency và tốc độ MV 4K dài.

## S15 · Lyrics Studio

- Logic Node: 15 ca gồm TXT chưa mốc, LRC UTF-8/BOM/CRLF, metadata lặp/offset, blank cue, trùng/sai/vượt mốc, giới hạn, shift atomic, clamp marker, boundary preview, chia đều và empty.
- Qt EXE self-test: nhập plain text, tap bằng playhead dừng, đổi thành blank, shift, từ chối shift quá bài/duplicate, undo, cancel, nhập UTF-8 LRC, preview dòng và blank, apply, mở lại draft. Kiểm thử kéo marker bằng Qt cục bộ; kiểm thử input ms, small viewport.
- MP4 landscape cue 233/733 ms phải hiện frames 7–21 ở 30 fps; portrait giữ 200/700 ms, frames 6–20; snapshot, cue text và backup phải khớp. Giữ visualizer, animation, timeline, thư viện và hồ sơ xuất.
- Kiểm tra thực tế còn mở: timing trong khi nghe bản thu thật, thiết bị âm thanh/độ trễ Windows vật lý, MV dài, 4K, khả năng đọc chữ dài và chuẩn bị text animation S16.

## S14 · Audio Visualizer

- Schema: 16 kiểu, giới hạn trường, màu, nguồn, version, TriTon/5, snapshot/config không được lệch; giữ project cũ.
- Geometry: 16 kiểu render pixel khác nhau, phản ứng với vector mức đo số so với 0, kiểm vị trí/màu/alpha và 3 tỷ lệ; đối chiếu cùng lệnh hình học JS/Python. Mẫu hình không phải bản thu.
- GUI: duyệt bốn nhóm, đổi từng kiểu, kiểm nguồn đo trên PCM im lặng, đổi Bass Pulse màu/vị trí/kích thước, mở lại bản nháp, xuất landscape TriTon/5. Kiểm pixel ring trên 30 frame MP4, hai tỷ lệ portrait giữ thiết kế S12; giữ dip/stripe S13, title, cue và codec. Phục hồi backup trong profile sạch không có kho gốc.
- Cần nghiệm thu tiếp bằng bài thu được cấp phép, stereo đối pha, các thể loại, MV 4–5 phút, 4K, tốc độ và sai khác canvas/Pillow trên Windows vật lý.

## S13 · Animation

- Xác minh schema và từ chối TriTon/2 hoặc /3 chứa animation; giữ project S12 cũ.
- Camera tại đầu/cuối, Linear/Smooth/Hold ở fps 24/30/60; kiểm tra crop pixel theo X/Y, layer fade và clip end exclusive.
- Kiểm tra dip tại frame trước/sau cắt, giới hạn nửa clip, lặp và giữ khung cuối; mẫu trắng/đen.
- GUI self-test thao tác preset, marker, dip, fade và save. Xuất 3 tỷ lệ từ PCM im lặng; hai video trim/loop S12, một slideshow S13. Đọc pixel kiểm tra dip, stripe zoom, timing title/lyrics cùng snapshot. Kiểm tra backup/restore hồ sơ sạch. Không thay thế nghiệm thu Windows vật lý.

**Trạng thái** · Chưa nghiệm thu. Các bước bên dưới mô tả cách xác minh ứng viên phát hành.

## Mốc đối chiếu v13.1

Trên bản sao 31 tệp văn bản của `eb2f993`, Python 3.12 trên Linux phát hiện hai lỗi thụt lề ở `audio-core/io_utils.py` dòng 5 và `render-core/exporter.py` dòng 6. Lệnh unittest của CI thu thập 0 test. ZIP giải nén ngoài cây nguồn báo `ModuleNotFoundError: No module named 'render_core'`. Chưa có kết quả chạy Windows, đọc WAV mẫu hoặc xuất MP4 thật từ lần kiểm tra này.

## Môi trường và dữ liệu

- Dùng thư mục thử sạch, môi trường Python bên ngoài cây nguồn và Windows với Python 3.10 theo [workflow gốc](.github/workflows/ci_build.yml). Ghi lại mọi thay đổi phiên bản.
- Kiểm tra `python --version`, `python -m pip freeze`, `ffmpeg -version` và `ffprobe -version`. Không đính kèm đường dẫn cá nhân hoặc thông tin truy cập trong log chia sẻ.
- Chuẩn bị tệp thử cục bộ đã được phép sử dụng, gồm WAV, MP3, FLAC, một tệp lỗi, một đường dẫn có dấu và khoảng trắng. Dùng bản thử có các mốc âm thanh dễ nhận biết gần đầu và cuối để so đồng bộ. Không lấy nhạc từ bên ngoài.
- Đặt tệp thử ở thư mục riêng. Bản v13.1 từng xóa `.pack_tmp`. Giữ test bảo vệ thư mục có sẵn khi chạy script mới.

## 12 phép thử

| Mã | Thao tác | Điều kiện đạt |
| --- | --- | --- |
| T01 | Biên dịch các thư mục Python theo [lệnh kiểm tra](AGENTS.md). | Không có SyntaxError hoặc IndentationError, kể cả ở hai tệp cũ. |
| T02 | Chạy unittest, sau đó thử cơ chế CI với thư mục test trống trong bản sao tạm. | Bộ chính chạy ít nhất một test có kiểm tra hành vi, không lỗi. Trường hợp 0 test phải làm bước CI thất bại. |
| T03 | Chạy script đóng gói, giải nén ZIP mới vào thư mục rỗng ngoài repo. Kiểm tra danh sách tệp và import bằng lệnh bên dưới. | Có đủ 4 tệp Python của `render_core/`, UI, tệp cấu hình mặc định và hướng dẫn cài đặt. Import trỏ vào bản giải nén. |
| T04 | Từ Windows sạch, làm theo README trong ZIP, mở ứng dụng khi thiếu WAV mẫu và kiểm tra nhật ký. | Mở được UI, không cần truy cập repo nguồn, có thể chọn tệp. Không hiện dữ liệu mô phỏng như một bản thu thật. |
| T05 | Mở lần lượt WAV, MP3, FLAC, thử tên có dấu, hủy hộp thoại rồi chọn tệp hỏng. | Chỉ còn một khung xem, hủy giữ tệp trước, chọn lỗi có cảnh báo và không thể xuất nhầm nguồn. |
| T06 | Đổi Waveform sang Spectrum, chọn lại tệp, quay về Waveform và xem nhãn xuất. | Chế độ hiển thị khớp lựa chọn, ghi rõ đầu ra là dạng sóng. |
| T07 | Lưu 1080p, 30 fps, 6000 kbps, 0,8 giây và một chủ đề. Đóng, mở lại, sau đó thử 4K. | Giá trị trên UI và tham số gửi đến bộ xuất trùng nhau. Không tự về 720p. |
| T08 | Xuất MP4 từ mẫu ngắn ở 30 fps cho 1280×720, 1920×1080, 2560×1440 và 3840×2160. | Mỗi tệp có hình H.264, tiếng AAC, kích thước và fps khớp. Thử mở và tua gần cuối từng tệp. Ghi thời gian dựng và cấu hình máy. |
| T09 | So sánh thời lượng nguồn và đầu ra. Đối chiếu thời điểm mốc âm thanh với tâm cửa sổ dạng sóng gần đầu và cuối. | Ngưỡng đề xuất cho đợt thử là sai lệch thời lượng và từng mốc không quá 100 ms. Ghi số đo thực tế cho từng tệp. |
| T10 | Xuất cùng một nguồn hai lần vào cùng thư mục, đối chiếu tên và checksum bản đầu trước và sau lần hai. | Hai đích riêng biệt, bản đầu giữ nguyên. |
| T11 | Mô phỏng FFmpeg lỗi hoặc đích không cho ghi trong môi trường thử. Chọn lại đích hợp lệ và thử lại. | Có thông báo và log, nút xuất hoạt động lại, không báo hoàn tất giả, không phá tệp có sẵn. |
| T12 | Đặt tệp cấu hình cá nhân giả, cache, log và dữ liệu giả trong bản sao thử. Kiểm kê ZIP và xem danh sách thay đổi Git. | Gói không chứa dữ liệu giả, cấu hình cá nhân hoặc mẫu chưa rõ quyền. CI chỉ tải gói đạt kiểm tra. |

## Kiểm tra độc lập sau giải nén

Chạy từ thư mục gốc của ZIP đã giải nén, sau khi cài thư viện trong môi trường sạch. Xóa các thiết lập PYTHONPATH trỏ về repo trong phiên thử.

```sh
python -c "from pathlib import Path; import render_core.exporter_v2 as e; p=Path(e.__file__).resolve(); print(p); assert p.parent == Path.cwd().resolve() / 'render_core'"
python app-ui/mainwindow_v13.1.py
```

Kiểm tra từng MP4 bằng cách thay tên tệp minh họa bên dưới. ffprobe xác minh luồng và thông số. Đồng bộ ở T09 cần kiểm tra riêng.

```sh
ffprobe -v error -show_entries stream=codec_type,codec_name,width,height,avg_frame_rate,duration:format=duration -of json "video-test.mp4"
```

## Chạy tự động từ cây mã nguồn

Chạy các lệnh trong [README](README.md). Bộ unittest kiểm tra danh sách tệp ZIP, loại dữ liệu ngoài phạm vi, từ chối thiếu exporter, giữ bản cũ và thư mục có sẵn, phần mở rộng âm thanh và trường hợp không có test. Công cụ `tools/verify_zip.py` mở bản giải nén trong tiến trình riêng, dùng Qt offscreen và một giây im lặng. Nó thử WAV, MP3, FLAC, hủy chọn, tệp hỏng, xuất 720p30, lỗi ghi, thử lại và khôi phục độ phân giải. T09 vẫn cần dữ liệu có mốc âm thanh để đo đồng bộ.

## Biên bản nghiệm thu

Mỗi lần chạy ghi commit, hệ điều hành, Python, phiên bản FFmpeg, máy thử và mã tệp thử. Ghi một dòng cho mỗi phép thử, tách theo độ phân giải cho T08 và T09.

| Mã | Cấu hình | Kỳ vọng | Kết quả đo | Trạng thái | Bằng chứng hoặc lỗi |
| --- | --- | --- | --- | --- | --- |
| T… | … | … | … | Chưa chạy | … |

Dùng các trạng thái Đạt, Không đạt, Bị chặn và Chưa chạy. Đối chiếu điều kiện phát hành trong [đặc tả](PROJECT_MASTER_SPEC.md).
