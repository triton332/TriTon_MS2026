# Nhật ký thay đổi

## Sprint 18 — Render Quality & Performance · V2.0 RC

- Chính sách CPU/Auto GPU, probe thực NVENC/QSV/AMF và fallback trước render; high target thích ứng pixel/fps, AAC 192k. UI single/batch, ước tính kích thước, lịch sử và thống kê render thực.
- Peak index max chính xác (không suy hao), cache khung liên tiếp khi tĩnh, khóa thời gian từng frame, kiểm stream/đồng bộ cấu trúc, dung lượng đích. Giữ schema, master và các nhánh cũ.
- Unit/Node, matrix 9 độ phân giải/tỷ lệ, 4K động, Auto fallback, video 4 phút FHD, EXE template 4K và regression/restore. V2.0 còn chờ nghiệm thu trên máy thật; chi tiết kết quả trong CI và báo cáo QA.


## Sprint 17 — Professional MV Templates & Branding

- Thư viện 8 template, bộ lọc, preview tỷ lệ, Brand Kit LYRAVONA phối hai màu tùy chỉnh và lưu mẫu độc lập. Native JSON TriTonTemplate/1 chặt, giới hạn 48 mẫu/256 KiB, ghi atomic, nhập kiểm tra và xuất tệp mới.
- Giữ lại media, cue, timeline, keyframe và thông số chất lượng; áp dụng style từ mẫu lên cấu hình S16, không đổi project schema. Thêm self-test UI và phép thử MP4 branded trong profile riêng. Giữ nhánh S16/S10 nguyên vẹn.
- Phần mở: ảnh/video mẫu theo chủ đề, nhiều brand kit/asset, backup thư viện mẫu tự động, Windows vật lý và MV 4K dài.


## Sprint 16 · Typography & Text Animation, 25/12/2026

- 6 preset kiểu chữ, 3 phông đóng gói, gradient, viền, bóng, case, cho title/artist/caption; hộp thoại preview motion và thông số.
- 20 hiệu ứng vào theo lớp/cue, cùng công thức JS/Python, cap thời lượng nửa đoạn, phối hợp alpha S13. Render text plate Qt rồi transform native theo frame; không đổi audio.
- TriTon/6, giữ định dạng cũ khi không có typography. Snapshot kiểm tra typography và anchor. Hồi quy và đọc pixel MP4; nghiệm thu MV dài/Windows vật lý còn mở.

## Sprint 15 · Advanced Lyrics Editor, 24/12/2026

- Lyrics Studio nạp LRC/TXT hoặc dán lời, cue chưa gắn mốc, Tap-to-Sync theo master clock, preview dòng hiện tại/kế tiếp, waveform marker kéo được, chỉnh ms, thêm/xóa/mốc ẩn, dịch mốc và Undo 50 thao tác.
- Bản nháp editor riêng, Apply kiểm tra thứ tự, thời lượng, trùng mốc; Cancel không đổi cue. Track caption có marker tua tới mốc. Không thay schema project/snapshot hay renderer cũ.
- Kiểm thử logic JS, EXE và pixel MP4 với timing mới, giữ các bản dọc S14. Chưa nghiệm thu lyric theo bài thu thật hoặc Windows vật lý.

## Sprint 14 · Advanced Audio Visualizer, 24/12/2026

- 16 hình học visualizer, thư viện 4 nhóm, mẫu trực quan và kiểm tra theo playhead, điều chỉnh nguồn đo, màu, kích thước, vị trí, độ nhạy, nét, alpha, glow.
- Waveform lấy peak và Spectrum FFT độc lập từng kênh, cùng 154 mức đo cho preview và native export; giữ renderer cũ khi không có visualizer.
- TriTon/5, kiểm tra schema, snapshot, draft, backup và restore; nhánh S13 giữ nguyên. Chưa nghiệm thu Windows vật lý, bài nhạc thật và MV dài 4K.

## Sprint 13 · Motion & Animation, 24/12/2026

- Editor keyframe nền Zoom/Pan X/Y, 4 mẫu, 3 kiểu nội suy, marker thời gian; opacity fade đầu/cuối mọi lớp hình, dip đen/trắng slideshow.
- Cùng frame-domain preview/render; thêm TriTon/4, validator, snapshot; giữ TriTon/2 và /3.
- Hồi quy và kiểm tra kết quả MP4 bằng pixel; Windows vật lý, crossfade và render MV dài chưa nghiệm thu. Nhánh S12 giữ nguyên.

## Sprint 12 · Background & Video, 24/12/2026

- Chọn video nền MP4/MOV/WebM/MKV, trim, lặp hoặc giữ khung cuối, slideshow tối đa 12 ảnh có thời lượng/thứ tự riêng và độ tối. Preview nền FFmpeg/Pillow giảm mẫu; output đọc source đã xác minh, không lấy soundtrack video.
- TriTon/3 mang ref SHA-256 của nguồn mới qua draft/.triton/snapshot/.tritonbak/kho sức khỏe. Dữ liệu S11 không có sequence vẫn dùng TriTon/2.
- Giữ nhánh S11. Chưa hỗ trợ clip ảnh/video hỗn hợp, chuyển cảnh, crop chủ động, preview full fps hoặc benchmark MV dài.

## Sprint 11 · Advanced MV Designer, 24/12/2026

- Thêm workspace nhiều lớp, chỉnh thời gian hiển thị, độ rõ, thứ tự, X/Y và kiểu chữ. Giữ Studio S10, master âm thanh và định dạng TriTon/2.
- Tách plate cover/title/artist khi có composition; renderer và preview dùng cùng quy tắc khoảng thời gian. Lưu composition trong nháp, tệp di động và bản dựng.
- Kiểm tra tự động timeline, alpha, thứ tự, lỗi schema, ba tỷ lệ và phục hồi kho; chưa nghiệm thu trên Windows vật lý.

## Sprint 10 · Sức khỏe kho, 24/12/2026

- Kiểm tra nháp chính, dự phòng, bản dựng, nguồn dùng chung và liên kết MP4 trong kho đang mở. Tính phần dung lượng dùng chung giữa dự án. Khi tham chiếu không đầy đủ, tạm ngừng phân loại tệp chưa dùng.
- Cho xem trước khi tìm lại một tệp hoặc nhiều tệp trong thư mục. Chỉ xác nhận khi nội dung khớp. Giữ lại bản hỏng của âm thanh và ảnh trước khi thay thế. MP4 giữ nguyên vị trí đã chọn, chỉ cập nhật đường dẫn trong Phát hành.
- Tắt dọn dữ liệu tự động lúc mở S10. Bản cũ có thể vẫn dọn tệp không được tham chiếu. Giữ nguyên định dạng dự án và sao lưu.
- Kiểm tra tệp hỏng cùng dung lượng, phục hồi một phần, ngắt giữa lúc đối chiếu, thay đổi sau khi xem trước, nguồn chung nhiều dự án và đọc lại sau khi khởi động. Dữ liệu kiểm thử mô phỏng. Kết quả Windows gắn với commit trong Actions.

## Sprint 09 · Thư viện toàn kho, 24/12/2026

- Thêm tìm tiếng Việt trên nháp và lịch sử xuất của kho đang mở. Tách đối chiếu mã bài, mã bản thu, tệp và tên. Mở đúng dự án, phiên bản, bản dựng hoặc lịch sử phát hành từng kênh.
- Thêm bước xem trước khi nhập nhiều tệp. Bỏ chọn tệp nghi trùng, chặn tệp lỗi, kiểm tra lại trước khi lưu một lần, đặt lại quyền và trạng thái duyệt trên bản mới. Giữ định dạng .triton, .tritonbak và lựa chọn kho của S08.
- Khi thử 1.000 bài, truy vấn tên có số 0384 khớp nhầm giữa mã bản thu. Tách tìm mã theo tiền tố từ tám ký tự và thêm kiểm tra hồi quy vào ứng dụng. Kiểm tra nhập trên hồ sơ trống, sao lưu S08 và dữ liệu thử im lặng. Kết quả Windows gắn với commit trong Actions.

## Sprint 08 · Sao lưu và phục hồi, 24/12/2026

- Tạo tệp .tritonbak từ nháp, bản dự phòng, tệp nguồn, bản dựng, lịch sử xuất, phát hành, số liệu và mục tiêu. Hỗ trợ kèm MP4 đã liên kết. Đọc lại bản sao trước khi công bố, không ghi đè tệp cùng tên.
- Kiểm tra toàn vẹn, phục hồi vào kho riêng, chuyển kho và ghi nhớ lựa chọn. S06 và S07 tiếp tục dùng kho gốc. Có thể hủy khi đang sao lưu hoặc phục hồi.
- Đã kiểm tra bằng dữ liệu mô phỏng, mở lại sau khi thoát và thử hồ sơ đích trống chỉ có bản sao. Kết quả chạy EXE trên Windows gắn với commit trong Actions. Chưa nghiệm thu trên hai máy vật lý.

## Sprint 07 · Hiệu quả nội dung, 24/12/2026

- Bổ sung Thống kê. Nhập giờ đăng thực tế và lượt xem ba mốc, ưu tiên mốc còn thiếu lâu nhất. So sánh YouTube và Facebook theo cùng định dạng và mốc. Xếp hạng riêng theo bài đăng và mã bài hát, lưu mục tiêu tăng trưởng theo kênh.
- Xuất báo cáo Excel bốn trang từ cùng dữ liệu, giữ riêng số 0 và ô trống, không ghi đè. S07 dùng chung kho và khóa với S06. Thống kê thêm hai bảng SQLite, không thay đổi lịch sử duyệt. Chế độ kiểm thử dùng thư mục riêng.
- Đã chạy 62 kiểm thử cục bộ với dữ liệu mô phỏng. Xem kết quả Windows theo commit trong Actions. Chưa xác minh trên máy người dùng hay với số liệu thật.

## Sprint 06 · Lịch phát hành, 24/12/2026

- Thêm bảng Phát hành riêng cho YouTube và Facebook. Hỗ trợ video xuất trong S06 và MP4 đã có. Lưu lịch theo giờ Việt Nam, gợi ý tiêu đề, chuẩn hóa hashtag và sao chép nội dung công khai.
- Lưu quyết định duyệt cùng phiên bản nội dung và mã đối chiếu của MP4. Chặn duyệt khi thiếu thông tin, tệp không đọc được hoặc đã thay đổi. Sửa sau duyệt sẽ yêu cầu duyệt lại. Giữ riêng hồ sơ từng kênh, không tự đăng lên mạng.
- Linux đạt 49 kiểm thử. Đã thử nhập video, sửa nội dung, tắt và mở lại, liên kết lại tệp và đối chiếu lịch từng kênh với MP4 im lặng. Xem kết quả đóng gói Windows theo commit trong Actions. Chưa thử trên máy cá nhân hay kho video lớn.

## Sprint 05 · Mở lại bản dựng từ lịch sử, 24/12/2026

- Thêm tùy chọn giữ bản dựng trên máy khi xuất lẻ và xuất nhiều tỷ lệ. Mỗi bản dựng dùng chung nguồn và ảnh theo mã SHA-256. Lời và thông số chỉ được lưu thêm vào lịch sử nếu chọn giữ. Bản dựng được ghi cùng dòng lịch sử sau khi xuất video thành công.
- Thêm bộ lọc, mở bản sao riêng và bỏ bản dựng có xác nhận. Khi mở, kiểm tra dữ liệu và tệp đính kèm. Bản sao không kế thừa quyền, quyết định duyệt, URL hoặc ghi chú riêng. Tệp .triton tiếp tục dùng TriTon/2.
- Linux đạt 37 kiểm thử. Sau khi đóng và mở phiên mới, xuất lại 9:16 từ lịch sử cho kết quả trùng 30/30 khung hình của video im lặng một giây. Chưa kiểm tra trên máy cá nhân hoặc với thư viện lớn. Xem lần chạy Windows của từng commit.

## Sprint 04 · Thiết kế MV, 24/12/2026

- Sửa thao tác **Gắn mốc** ở dòng trống có thời gian từng làm mất mốc của dòng kế tiếp. Chỉ thay mốc đầu trên dòng đang chọn. Giữ mốc lặp và ký tự xuống dòng. Kiểm tra hai trường hợp trong bản đóng gói.
- Sửa lỗi cắt mất mặt trăng khi chọn mẫu Ballad ở 9:16. Trên mẫu theo thể loại, khung dọc giữ trọn chiều ngang của mặt trời hoặc mặt trăng khi chuyển động. Nếu có bìa, lấy vùng đồi bên trái. Ảnh riêng, mẫu Nguyên bản và 16:9 giữ cách lấy hình cũ. Kiểm tra cả hai biên chuyển động trong bản đóng gói.
- Bổ sung chỉnh chữ trực tiếp, ba phông/kiểu chữ, màu và cỡ theo từng tỷ lệ. Sửa tình huống thao tác kéo nhanh chỉ nhận nhấn và thả. Lấy tọa độ cuối khi thả chuột. Đã thử bằng Qt trên Linux với cửa sổ 1366 × 768.
- Thêm Ballad, Acoustic, City Pop, EDM, chuyển động nền và logo. Trình xem và MP4 dùng cùng bố cục, phông đóng gói và hàm chuyển động tương ứng.
- Nhập TXT hoặc LRC theo dòng, hiển thị mốc trống để ngắt phụ đề. Lưu thiết kế và mốc trong TriTon/2. Giữ nhập dự án S03. Tách lịch sử xuất cục bộ khỏi dự án.
- Xuất nhiều tỷ lệ cho cùng bản thu và giữ nguyên lựa chọn ban đầu. Kiểm tra tự động cả ba MP4 bằng cách giải mã chính khung hình.
- Linux đã qua 29 kiểm thử, mở dự án S03 và lưu lại S04. Các bài thử dùng âm thanh im lặng và dòng kiểm tra. Chưa đo tải bài dài có hiệu ứng 4K. Kiểm tra Windows theo từng commit trong Actions.


## Sprint 03 · Bản thử quản lý dự án, 24/12/2026

- Thêm lưu và mở dự án ngoại tuyến. Tệp .triton là ZIP gồm project.json theo lược đồ TriTon/1 và dữ liệu theo mã SHA-256. Kiểm tra danh mục, dung lượng, cấu trúc và dữ liệu trước khi thay phiên đang mở. Lưu tệp tạm trước khi thay đích. Tách kho nháp khỏi S02.
- Thêm thư viện có tìm kiếm, mã bài và mã phiên bản bền vững, chọn bản chính, quyền và trạng thái riêng cho YouTube, Facebook. Không có kết nối để tự đăng hoặc tự xác minh quyền.
- Thêm ảnh nền, bìa, logo, xuất theo lô và ba tỷ lệ. Giữ chế độ dựng cũ của v13.2 tách biệt.
- Đã thử trên Linux với Qt 5.15.19 và FFmpeg 7.1.6. Đạt 21 kiểm thử. Đã tái mở sau khi buộc tiến trình dừng, đối chiếu dữ liệu nháp, thử đường dẫn tiếng Việt và từ chối gói hỏng. Kiểm tra MP4 1280 × 720, 720 × 900, 720 × 1280 bằng im lặng. Xem kết quả Windows của từng commit trong Actions.
- Chưa đánh giá chất lượng nghe bằng bản thu âm nhạc hay hiệu năng ở dung lượng tối đa. Xem [hướng dẫn](tools/HUONG_DAN.txt) trước khi chuyển dự án.

## Sprint 02 · Nhánh thử Windows

### 24/12/2026 · Kiểm tra khi đổi bài

- Trên `17ac848`, chọn nền Trăng tím rồi nhập WAV làm mất nền đã chọn. Đổi nền, chọn bài khác rồi quay lại cũng mất nền. Bản sửa giữ nền riêng cho từng tệp trong phiên.
- Nhập WAV hợp lệ rồi mở tệp hỏng từng cho phép xuất nhầm bài trước. Nút xuất nay bị khóa khi đọc và khi cả lượt nhập thất bại. Chọn lại bài để mở khóa. Hộp thoại xác nhận ghi tên tệp nguồn. Đã đưa các tình huống này vào phép kiểm tra EXE.
- [Lần chạy Windows đầu tiên của giao diện tích hợp](https://github.com/triton332/TriTon_MS2026/actions/runs/51388270266) dừng khi khởi động EXE. Sau khi dùng nền tảng Windows gốc và đặt đường dẫn Qt WebEngine, [lần chạy kế tiếp](https://github.com/triton332/TriTon_MS2026/actions/runs/51407688277) qua 11 kiểm thử, mở EXE ở ngoài cây mã nguồn và xuất 720p30. Phép thử mới sử dụng cùng cấu hình đồ họa với chế độ mở thông thường trên Windows.
- Đo ở `17ac848` trên Linux với Qt 5, FFmpeg và tín hiệu kiểm thử phi âm nhạc có sẵn trong SciPy 1.17.0. Dùng hai đoạn 100 ms ở tâm 0,5 và 2,5 giây. Với 720p, 1080p, 1440p và 2160p ở 30 fps, so tâm vệt sáng giữa khung dạng sóng với tâm đoạn AAC đã giải mã. Cả 8 mốc lệch dưới một khung hình. Dữ liệu thử ở ngoài kho.
- Lượt riêng trên Linux dùng 4 phút im lặng stereo ở 720p30, phổ tần. FFprobe xác nhận 7.200 khung hình, cả H.264 và AAC dài 240,000 giây. Chưa đo chất lượng nghe bằng một bản thu nhạc hoặc tốc độ trên máy người dùng.

### Tích hợp giao diện

- Tích hợp giao diện tiếng Việt qua PyQt5, Qt WebEngine và QWebChannel. Giữ đường chạy ZIP v13.2 riêng.
- Nhập nhiều tệp, nghe thử, tua, lặp, chỉnh âm lượng và hiển thị dạng sóng hoặc phổ tần theo thời gian. Ba mẫu chỉ dùng xem bố cục.
- Tùy chỉnh tên bài, nghệ sĩ, hình nền, màu sóng và chiều cao. Xuất toàn bộ bài sang MP4 bằng FFmpeg và kiểm tra lại với FFprobe. Cho phép hủy và chặn ghi đè.
- Chạy từ gốc nhánh thử sau khi cài FFmpeg, FFprobe và các gói trong `requirements-preview.txt` bằng lệnh `python tools/windows_preview.py`. Xem [hướng dẫn](tools/HUONG_DAN.txt).
- Bộ kiểm thử EXE nạp một giây im lặng vào chính giao diện, chuyển phổ tần, xuất và kiểm tra 720p30. Kiểm tra bằng bản thu thực tế là bước riêng.

## v13.2 · Chưa phát hành

### 23/12/2026 · Sprint 01

- Sửa hai lỗi thụt lề. Thay test luôn đúng bằng sáu kiểm thử, thêm cơ chế báo lỗi khi bộ test rỗng. Bốn test đóng gói đã tái hiện lỗi trên mã cũ.
- ZIP dùng danh sách 10 tệp, bao gồm `render_core/`. Không xóa `.pack_tmp` có sẵn. Không kèm nhạc, cấu hình cá nhân, cache hay log. Lịch sử [tệp mẫu](https://github.com/triton332/TriTon_MS2026/commit/7be39d5d38ecfd5d58f5c217685225dc17778ac1) chưa cho biết quyền phân phối. Tệp gốc vẫn tồn tại trên GitHub.
- Chuyển bộ xuất sang MoviePy 2.2.1. Bỏ phụ thuộc WAV mặc định, xử lý lỗi đọc, giữ một viewer và khôi phục độ phân giải. Đổi tên riêng cho từng lượt xuất và dọn tệp tạm.
- Đã biên dịch và qua 6/6 test trên Linux với Python 3.12.16 và FFmpeg 7.1.6. Gói giải nén mở được bằng Qt offscreen, nhận WAV/MP3/FLAC im lặng, xử lý lỗi ghi mô phỏng, dựng lại và giữ nguyên bản trước.
- Thử riêng bộ xuất từ ZIP với một giây im lặng, 30 fps. ffprobe xác nhận H.264/AAC và hai luồng dài 1,000 giây ở 1280×720, 1920×1080, 2560×1440 và 3840×2160. Chưa đo độ lệch với bản thu có tín hiệu hoặc tải dựng dài.
- Kiểm tra giải phụ thuộc Python 3.10 Windows x64 bằng pip dry-run. Chưa nghiệm thu ứng dụng trên máy Windows thực.

### 23/12/2026 · Khởi động

- Đánh dấu `backup/v13.1` và tạo `stabilize/v13.2` từ [eb2f993](https://github.com/triton332/TriTon_MS2026/commit/eb2f993a3e892dad1d1d1b4dfb72f9a9c91a0385) trên `dev`.
- Thêm [đặc tả](PROJECT_MASTER_SPEC.md), [kiến trúc](ARCHITECTURE.md), [lộ trình](ROADMAP.md), [backlog](BACKLOG.md), [kế hoạch kiểm thử](TEST_PLAN.md), [hướng dẫn cho trợ lý](AGENTS.md) và nhật ký này.
- Giữ nguyên mã ứng dụng, workflow và tệp mẫu. Lỗi ZIP, lỗi cú pháp, việc không phát hiện test và các rủi ro khi xuất vẫn đang mở.

## v13.1 · Mốc mã nguồn 17/10/2025

[Commit eb2f993](https://github.com/triton332/TriTon_MS2026/commit/eb2f993a3e892dad1d1d1b4dfb72f9a9c91a0385) có giao diện PyQt5 v13.1, thiết lập render, chỉ báo tiến độ và nhật ký. Tên phiên bản lấy theo mã giao diện. Chưa có kết quả nghiệm thu Windows hoặc bản phát hành GitHub tại mốc rà soát.
