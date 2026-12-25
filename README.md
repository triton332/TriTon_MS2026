# TriTon Music Studio 2026 · Sprint 18 / V2.0 RC

## Render Quality & Performance · S18 (V2.0 RC)

Trong **Video đầu ra** hoặc hộp Xuất video/Xuất loạt, chọn **Chuẩn** (4/6/12 Mbps cũ, AAC 128 kbps) hoặc **High quality** (bitrate mục tiêu = max(giá trị cũ, ceil(width × height × fps × .18/1e6)), giới hạn 80 Mbps; AAC 192 kbps). Đây là VBR target, không bảo đảm kích thước/bitrate thực. 4K 16:9 30 fps high → 45 Mbps; 60 fps → 80 Mbps. CPU libx264 mặc định; Auto GPU thử NVENC, QSV, AMF thực sự ở độ phân giải/fps yêu cầu trước khi chọn. Nếu không qua probe, CPU; nếu lỗi sau khi chạy, giữ tệp cũ, xuất lại CPU. GPU chỉ tăng tốc encode, compositing/analysis vẫn CPU. Sau xuất xem encoder thực, thời gian, fps render, kích thước và chênh thời lượng A/V; lịch sử có telemetry. Chọn lại policy khi mở bản dựng (theo phiên, không đổi schema). 
- S18 dùng peak-index chính xác theo block 64 khi xuất waveform, frame cache liên tiếp chỉ khi dữ liệu và trạng thái hình giống nhau. Không giảm FPS hoặc độ phân giải. Không cache khung động/sequence; giữ một caption plate.
- Kiểm tra đích, dung lượng ước tính, stream H.264/AAC, yuv420p, frame count, fps, sample rate, channels, thời lượng, start-time A/V; chỉ publish file sau kiểm tra. Hủy/lỗi không ghi đè.
- Tỷ lệ 4:5 dùng cạnh ngắn tương ứng mức resolution (1080×1350, 1440×1800, 2160×2700); 9:16 1080×1920, 1440×2560, 2160×3840. Kích thước thực luôn hiển thị.
- V2.0 RC (ứng viên nghiệm thu), giữ TriTon/6 và S10/S17. QA dùng PCM im lặng, đồ họa test. Chưa nghiệm thu GPU vật lý, MV 4K 4 phút, nhạc/lyric thật, bộ cài ký số. Không chạy đồng thời hai bản dùng chung profile.


## MV Template Library · S17

Mở bản thu → **Mẫu MV** → chọn 8 template Ballad, Bolero, Pop, EDM, Acoustic, Cinematic, LYRAVONA Signature, Reels Focus. Lọc theo thể loại, xem bố cục 16:9 / 4:5 / 9:16 với minh họa tĩnh, chọn đổi tỷ lệ hoặc giữ tỷ lệ hiện tại. Brand Kit phối màu trắng bạc / deep indigo hoặc hai màu riêng cho title, artist và visualizer; logo và metadata của Anh giữ nguyên. Áp dụng mới thay đổi thiết kế; xem MV chính. Mẫu thay layout 3 tỷ lệ, typography, visualizer, chuyển động nền mặc định và màu; giữ media, lyric, timeline, keyframe, chất lượng xuất và master. Mẫu lưu trong profile cục bộ, tối đa 48; lưu hiện tại, nhập/xuất .tritontemplate (không kèm asset, không overwrite). Tệp project vẫn TriTon/6, S16 mở được; template riêng không thuộc backup kho, xuất từng mẫu trước chuyển máy. Lịch sử dùng nhãn preset legacy, không giữ tên template sau áp dụng. Nền minh họa là stock của ứng dụng và mức visualizer giả lập hình ảnh, MV thật dùng media/mức đo của nguồn được cấp quyền. Chưa có import font/logo brand kit riêng, template video asset hoặc quản lý brand kit đa thương hiệu.


Bản thử Windows chạy ngoại tuyến trên nhánh `sprint18/render-quality-v2`. Xem [hướng dẫn tiếng Việt](tools/HUONG_DAN.txt). Tệp `.triton` chứa bản thu gốc, hình ảnh và thông tin riêng của dự án. Không đưa các tệp đó vào Git. Chỉ mở dự án từ nguồn tin cậy.

## Typography Studio · S16

Mở MV Designer → chọn Tiêu đề, Nghệ sĩ hoặc Lời bài hát → Typography & Animation. Chọn 6 preset Ivory Serif, Gold Editorial, Ice Neon, Rose Cinema, Clean Subtitle, Modern Mono. Tinh chỉnh phông (Studio Serif, Inter, Inter Bold đã đóng gói), chữ nguyên bản/in hoa/thường, hai màu, gradient, màu/độ dày viền và bóng. Kích thước và vị trí X/Y vẫn chỉnh riêng theo tỷ lệ ở inspector; phong cách và motion áp dụng cùng lớp cho cả 3 tỷ lệ. Khi dùng kiểu S16, điều khiển font/màu cũ bị khóa; Dùng chữ cũ để bỏ kiểu của lớp. Apply mới ghi cấu hình.

20 motion chia Classic, Cinematic, Kinetic, Expressive; một motion vào mỗi lớp hoặc mỗi dòng cue, 100–3000 ms và cường độ 0–100%. Tựa/nghệ sĩ bắt đầu ở đầu lớp; lyrics bắt đầu tại cue hoặc đầu lớp (mốc muộn hơn). Với lớp/cue ngắn, thời lượng hiệu ứng không quá nửa đoạn để còn thời gian đọc; hiệu ứng về vị trí, tỉ lệ và alpha chuẩn khi kết thúc. Fade In/Out S13 vẫn hoạt động. Preview hộp thoại là minh họa chữ giữa khung; Áp dụng rồi tua đầu lớp/cue để xem trong MV. Không có chuyển động riêng từng ký tự, exit motion ngoài fade S13 hay karaoke từng từ. Chữ dài tự nén ngang theo giới hạn một dòng; không có import font tùy ý. Preview canvas và native resize có thể khác nhẹ chống răng cưa.

Dùng S16 Typography tạo TriTon/6; S16 đọc TriTon/1–5, S15 không mở TriTon/6. Sao lưu kho S15 trước, giải nén riêng và không chạy đồng thời. Rollback bằng backup trước S16 vào kho riêng. Không đổi media master.

## Lyrics Studio · S15

Chọn MV Designer → Lời bài hát → Lời & phụ đề (hoặc Thiết kế → Lời & phụ đề). Nhập LRC/TXT UTF-8 tối đa 1 MB, hoặc Dán lời. LRC có mốc [mm:ss.xxx], offset mili giây, mốc lặp và mốc rỗng (ẩn lời); văn bản thuần tạo các dòng chưa gắn mốc. Mỗi bản thu tối đa 1.000 dòng, 300 ký tự/dòng, mốc tăng nghiêm ngặt trong thời lượng master. Thay nội dung hoặc thêm cuối; nút Hoàn tác tối đa 50 thay đổi trong phiên.

Chọn dòng, phát bản thu, bấm Tap-to-Sync hoặc phím T khi không gõ văn bản: lấy mili giây tại playhead và chọn dòng tiếp theo. Có thể tạm dừng, tua ±1s, bấm vị trí waveform hoặc nút ↦ của dòng. Chỉnh số giây đến 0,001 giây, kéo marker (giới hạn giữa các mốc liền kề), xóa/thêm dòng và mốc ẩn. Chia đều chỉ khi mọi dòng chưa gắn mốc (ước tính, phải nghe lại). Dịch số mili giây toàn bộ hoặc từ dòng chọn; không áp dụng nếu vượt bài hoặc đảo/trùng mốc. Preview trong editor hiện dòng đang phát và dòng kế tiếp; preview MV chính sau Áp dụng. Marker trên track lời bấm để tua; kéo marker trong editor. Hủy hoặc đóng hộp thoại không ghi bản lời nháp; playhead có thể thay đổi.

S15 dùng nguyên cue [ms,text] của S14, không tạo phiên bản project mới, S14 mở được dữ liệu đã áp dụng (trừ nếu có định dạng mới ở sprint sau). Lưu dự án, bản dựng và backup như cũ. Không có nhận dạng giọng hát, tự căn từng chữ, karaoke tô từ, nhiều dòng đồng thời, export LRC riêng hay text animation (S16). Preview chữ trong editor không phản ánh typography/render toàn khung. Mốc chính xác đến ms nhưng độ phân giải hiển thị phụ thuộc fps. Trước khi thử, sao lưu kho S14, giải nén riêng, không chạy đồng thời. Thử một đoạn ngắn với nguồn có quyền sử dụng.

## Audio Visualizer · S14

Trong MV Designer, chọn track Sóng nhạc → Audio Visualizer (hoặc Audio Visualizer trong Thiết lập). 16 kiểu chia 4 nhóm Classic & Elegant, Modern & Digital, Cinematic & Artistic, EDM & Dance. Chọn kiểu và nguồn Waveform (biên độ) hoặc Spectrum (tần số), hai màu/gradient, kích thước, biên độ hình, X/Y, độ nhạy, độ dày, độ rõ, ánh sáng viền. Chọn kiểu khác đặt lại tham số theo preset. Thumbnails và Xem mẫu là dữ liệu hình minh họa, không phải nhạc. Xem tại playhead đo bản thu đã nạp; preview trong hộp thoại là cận cảnh giữa khung, vị trí thật xem trong MV sau Áp dụng. Nút Dùng sóng cũ trả về renderer trước S14. Chỉnh thời gian và Fade ở timeline.

Có visualizer mới lưu TriTon/5; các định dạng 1–4 cũ vẫn đọc được. S13 không mở TriTon/5; sao lưu trước S14, thử thư mục riêng, không chạy đồng thời. Quay lại S13 bằng backup trước S14 trong kho riêng. Mỗi bản thu có một lớp visualizer; không tạo nhạc, chưa nhận dạng beat, không GPU. Glow mô phỏng viền sáng; canvas và Pillow có thể khác nhẹ về viền/chống răng cưa, cùng hình học và dữ liệu đo. Kích thước và X/Y theo phần trăm khung; biên độ áp dụng tùy hình, thiết lập lớn gần biên có thể bị cắt. Thử xuất một đoạn ngắn trước MV dài.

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

## Motion & Animation · S13

Trong MV Designer, chọn Hình nền rồi **Animation · Keyframe / Fade / Chuyển cảnh** (hoặc nút Animation nền ở Thiết lập). Có 4 mẫu: Cinematic push in, Slow pull out, Pan trái → phải, Pan dưới → trên. Tua playhead trước khi mở để thêm keyframe tại mốc đó; chỉnh giây, Zoom 100–200%, X/Y vị trí vùng cắt 0–100% và Linear, Smooth hoặc Hold (áp dụng từ key hiện tại đến key sau). Tối đa 32 mốc, thứ tự tăng dần, mốc tuyệt đối theo bài nhạc. Bấm Áp dụng rồi chọn dấu kim cương trên timeline để xem. Keyframe thay thế preset chuyển động nền cũ; xóa keyframe để dùng lại preset.

Mỗi lớp hình có Fade In/Out 0–30 giây tính từ đầu/cuối lớp, giữ opacity gốc; khi chồng lấn dùng bao nhỏ hơn. Chuyển cảnh slideshow cắt trực tiếp, Dip to black hoặc Dip to white (0,1–5 giây tổng danh nghĩa; mỗi phía tối đa nửa clip). Không đổi thời lượng ảnh hoặc audio master. Có thể xóa animation riêng từng lớp. Chưa có crossfade chồng ảnh, tuỳ chỉnh curve Bézier, xoay, keyframe các lớp ngoài nền hay nhiều clip video.

Có animation lưu TriTon/4; TriTon/2 và /3 cũ vẫn đọc được. **S12 không mở TriTon/4.** Sao lưu toàn kho trước khi thử, giải nén thư mục riêng, không chạy đồng thời các bản. Khi quay lại S12 dùng backup giữ trước S13 và phục hồi vào kho riêng.

## Background & Video · S12

Chọn **Video nền / Slideshow** trong Thiết lập hoặc chọn track Hình nền trong MV Designer. Chọn một video (MP4/MOV dạng ftyp, WebM/MKV) tối đa 120 MB, hoặc tối đa 12 ảnh PNG/JPEG/WebP tĩnh, 10 MB/ảnh. Kéo thả nguồn vào vùng nhận tệp. Video có điểm vào/ra theo giây, tối thiểu 0,1 giây; ảnh có thời lượng và nút lên/xuống. Chọn lặp đoạn hoặc giữ khung cuối, độ tối nền 0–75%, rồi bấm Áp dụng. Chọn Về nền tĩnh để quay về nguồn cũ. Click mẫu nền hoặc nhập ảnh nền tĩnh cũng sẽ chuyển khỏi chế độ S12.

Nền giữ nguyên thời lượng bài nhạc, bắt đầu ở mốc bắt đầu của lớp nền; nguồn âm thanh từ video nền bị loại bỏ hoàn toàn. Khung được crop giữa, giữ tỷ lệ; preview dùng ảnh JPEG từ FFmpeg/Pillow ở kích thước giảm và khoảng 5 khung/giây khi phát, tua khi dừng theo frame đầu ra. Xuất sử dụng nguồn gốc, decoder FFmpeg theo fps xuất, không dùng preview proxy. Hình ảnh có thể khác nhẹ vì nội suy và lấy mẫu; S13 có dip cho slideshow và crop bằng Zoom/Pan; chưa ghép video với slideshow hoặc tăng tốc GPU.

Dữ liệu có sequence dùng TriTon/3 nếu không có animation; dự án chỉ dùng thiết kế cũ vẫn lưu TriTon/2. **Không mở TriTon/3 bằng S11.** Trước khi nâng cấp, tạo .tritonbak bằng S11 và giữ ngoài kho. S12 giữ nguyên file nguồn theo SHA-256 và bao gồm chúng trong .triton/bản dựng/sao lưu, health scan. Tối đa 512 MB toàn dự án và 30 phút; các nguồn chưa dùng được giữ nguyên như S10.

## MV Designer V2.0 · nền tảng S11

Mở một bản thu, chọn **MV Designer** cạnh tỷ lệ khung. Timeline có 7 lớp hình và track master âm thanh. Chọn tên lớp hoặc clip; kéo hai mép để chỉnh thời gian, kéo thân để di chuyển, dùng inspector để đặt mốc chính xác đến mili giây, ẩn/hiện, chỉnh độ rõ và đổi thứ tự các lớp hình trên nền. Nhấp vùng trống hoặc track master để định vị. Chữ có X/Y, cỡ, phông, màu độc lập theo tỷ lệ; có thể kéo chữ trực tiếp trong khung. Mốc kết thúc trống nghĩa là đến hết bài. **Xong** trở về Studio cũ; **Thiết kế** giữ các preset S10.

Thời gian, độ rõ và thứ tự lớp dùng chung các tỷ lệ. Mỗi lớp hiện chỉ có một clip; nền nằm dưới cùng, âm thanh không bị cắt/mix, các vị trí ảnh bìa/logo cố định như S10. LRC cũ vẫn dùng được. Video nền và slideshow được thêm ở S12; compositing tuỳ ý, thư viện visualizer và text animation còn trong các sprint tiếp theo. Không có AI tạo âm nhạc/video trong S11.

Nháp, .triton và bản dựng giữ thiết kế mở rộng. Trước khi thử S11, sao lưu kho S10 bằng .tritonbak và lưu dự án riêng. S10 có thể đọc tệp TriTon/2 nhưng sẽ bỏ qua hiệu ứng timeline S11; không dùng S10 để xuất lại dự án đã dựng trên S11. Giữ nhánh S10 nguyên trạng.

## Sức khỏe kho

1. Chọn **Dự án → Kiểm tra sức khỏe kho** hoặc **Toàn kho → Kiểm tra kho**. Quét kho đang mở để đối chiếu âm thanh, ảnh và MP4 có liên kết. Xem những dự án, nháp dự phòng và bản dựng dùng chung một tệp trong **Chi tiết**. Không cần mở được dự án lỗi để kiểm tra.
2. Mục **Dự án** thống kê các tệp nguồn đọc được trong từng nháp hiện tại, tính một lần cho mỗi mã nội dung. Dung lượng dùng chung đã nằm trong số của từng dự án. Thẻ **Nguồn trong kho** tính cả nguồn dự phòng và tệp chưa dùng. MP4 hiển thị riêng, kể cả video liên kết ở ngoài kho. Các số này không bao gồm cơ sở dữ liệu hay dung lượng toàn ổ đĩa.
3. Chọn **Chọn tệp…** để tìm một nguồn hoặc **Tìm trong thư mục…** để đối chiếu nhiều tệp, kể cả trong thư mục con. Bước xem trước chỉ đề xuất nội dung khớp SHA-256. Kiểm tra từng dòng, bỏ chọn các mục chưa muốn sửa rồi xác nhận. Kiểm tra lại kết quả từng tệp nếu ổ rời bị ngắt giữa chừng.
4. Ứng dụng chép lại nguồn vào kho, giữ riêng bản hỏng trong thư mục Recovery và chỉ đổi liên kết phát hành của MP4. Lịch sử xuất, thông tin duyệt và số liệu vẫn còn. Tệp được kiểm tra lại ngay trước khi phục hồi. Không có bản đúng thì dùng bản sao lưu riêng.
5. S11 giữ nguyên tệp **Chưa dùng** khi mở ứng dụng. Nếu thiếu thông tin tham chiếu, mục liên quan được đánh dấu **Chưa xác định**. Bản sao .tritonbak không chứa tệp chưa dùng và thư mục Recovery. Xem [hướng dẫn mục 49–54](tools/HUONG_DAN.txt).

## Thư viện toàn kho

1. Chọn **Toàn kho** ở cột Thư viện hoặc **Dự án → Thư viện toàn kho**. Tìm không dấu theo bài, nghệ sĩ, tệp, dự án hoặc tám ký tự đầu của mã. Danh sách được đọc từ nháp và lịch sử xuất trong kho đang mở. Muốn đưa dự án nằm ngoài kho vào danh sách, hãy mở tệp .triton trước.
2. **Trùng tên** gợi ý kiểm tra hai mã bài có tên giống nhau sau khi bỏ dấu. **Trùng tệp** đối chiếu SHA-256 của dữ liệu gốc giữa các mã bản thu. Đổi tên tệp vẫn nhận ra. Thay đổi thẻ hoặc mã hóa lại có thể làm mã tệp khác. Ứng dụng giữ riêng các bài và phiên bản.
3. **Nhập hàng loạt** kiểm tra WAV, MP3, FLAC, OGG trước khi ghi. Chọn dự án đích, kiểm tra các tệp bỏ chọn, gán phiên bản nếu cần và bấm **Nhập**. Nút **Nhập âm thanh** cũ vẫn nhập trực tiếp. Xem [hướng dẫn mục 43–48](tools/HUONG_DAN.txt).
4. Chọn **Hồ sơ** ở dòng bản thu để đổi tên phiên bản hoặc chọn bản chính trong dự án đó. **Thêm phiên bản** cho phép dùng mã bài đang xem ngay cả khi tạo một dự án mới. Mỗi bản mới cần xác nhận quyền và duyệt riêng.
5. Chọn **Video** và tên kênh để xem nhật ký phát hành của đúng MP4. Bộ lọc **Đã đăng** dựa vào trạng thái hiện tại trong hồ sơ phát hành. MP4 nhập rời thiếu liên kết bài vẫn xem trong **Phát hành**.

## Sao lưu và phục hồi toàn kho

1. Đóng các bản trước. Giải nén S11 vào thư mục chương trình riêng. S11 dùng lại kho đang chọn ở S08 hoặc S09, mặc định là kho gốc. Mỗi thời điểm chỉ chạy một bản.
2. Mở **Dự án → Sao lưu và phục hồi**. Kiểm tra tên kho đang dùng. **Tạo bản sao** ghi tệp `.tritonbak` mới rồi đọc lại và đối chiếu trước khi bàn giao. Nên giữ bản sao trên ổ khác. Tệp chứa dữ liệu riêng, không mã hóa. Chỉ mở bản sao từ nguồn tin cậy.
3. Mặc định ứng dụng kèm các MP4 liên kết trong Phát hành. Nếu thiếu video, dùng **Phát hành → Chọn lại tệp** hoặc bỏ chọn **Kèm MP4 đã liên kết** để giữ hồ sơ và các dữ liệu còn lại. Tệp .triton rời, báo cáo Excel, video chưa liên kết và các kho khác cần lưu riêng.
4. Chọn **Kiểm tra tệp** để xem ngày, dung lượng và số lượng từng nhóm dữ liệu. Chỉ khi chọn **Phục hồi vào kho mới** ứng dụng mới tạo bản phục hồi riêng. Nếu muốn chuyển máy, chỉ cần chép tệp sao lưu đã kiểm tra và mở bằng S11 trên máy đích.
5. Chọn **Mở kho vừa phục hồi**, sau đó chọn nháp trong **Dự án**. S11 nhớ kho vừa mở. Trở về kho trước bằng **Dự án → Sao lưu và phục hồi → Kho trên máy → Mở kho**. Không có bước gộp hoặc ghi đè kho. Xem [hướng dẫn mục 36–42](tools/HUONG_DAN.txt).

## Theo dõi hiệu quả sau phát hành

1. Kiểm tra đang mở đúng kho. Mỗi kho có nháp, lịch, mục tiêu và số liệu riêng.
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
- S11 dùng TriTon/2 và đọc được tệp .triton của S03 đến S09. Hãy lưu thành tệp mới để giữ khả năng quay lại S03.

## Dựng lại từ lịch sử

1. Đánh dấu **Giữ bản dựng trên máy** khi xuất lẻ hoặc xuất loạt. Mặc định tắt. Mỗi video thành công có một bộ thông số riêng nếu đã chọn giữ.
2. Trong **Lịch sử**, bật **Chỉ hiện bản dựng đã giữ**, chọn **Mở bản sao**. Dự án hiện tại được lưu nháp trước. Dự án mới chứa một bản thu với đúng tỷ lệ, hình, chữ, hiệu ứng, lời và thiết lập đã xuất. Quyền, trạng thái duyệt và URL cần xác nhận lại.
3. **Ctrl+S** lưu dự án di động. **Chi tiết → Bỏ bản dựng** yêu cầu xác nhận. Video, dòng lịch sử và dự án đã mở vẫn còn.

Kho gốc của S06 đến S11 nằm tại `%LOCALAPPDATA%\TriTonStudioS06`. Bản dựng đã giữ bao gồm cả lời trong SQLite và tham chiếu đến tệp nguồn dùng chung trên máy. Dữ liệu không mã hóa. Xem [chi tiết lưu trữ](tools/HUONG_DAN.txt) trước khi dọn máy.

## Kiểm tra và khôi phục

[Workflow Windows](.github/workflows/windows_preview.yml) chạy test, đóng gói EXE rồi mở bản sao ở thư mục khác. Phép kiểm tra tích hợp tạo hai phiên bản từ WAV im lặng, thử phục hồi nháp, mở tệp di động, xuất loạt dọc rồi xuất ngang. Hồ sơ riêng TriTonStudioS13-test kiểm tra số liệu, Excel, sao lưu, phục hồi và chuyển kho. Quy trình mở lại EXE trong hồ sơ trống thứ hai với duy nhất tệp sao lưu sau khi đổi tên kho nguồn. EXE kiểm tra truy vấn tiếng Việt, mở lịch sử duyệt, hủy nhập, từ chối tệp thay đổi và ghi bốn bản thu theo hai mã bài. Bài thử sức khỏe kho tạo một nguồn thiếu, một nguồn hỏng cùng kích thước và một MP4 đổi vị trí. Kiểm tra hủy, từ chối tệp sai và phục hồi qua thư mục mới. Không đưa dữ liệu thử vào gói tải xuống.

[Bộ kiểm tra MP4](tools/verify_mv.py) giải mã từng khung để kiểm tra mốc bật và tắt phụ đề trên ba tỷ lệ, đối chiếu lịch sử và tệp dự án. Để quay lại [S09](https://github.com/triton332/TriTon_MS2026/tree/acfc764f429a06428e0f02d2804e17e8503dd860), đóng S11 và sao chép riêng thư mục dữ liệu nếu muốn giữ các tệp chưa dùng. S09 có thể dọn tệp không còn tham chiếu khi khởi động. Hai bản dùng chung dữ liệu. Muốn xem trạng thái trước khi sửa, phục hồi bản sao trước đó vào kho riêng.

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
