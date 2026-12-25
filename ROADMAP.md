# Lộ trình phát triển

## S18 · Render Quality & Performance (V2.0 RC)

Kế thừa S17 commit 29c3260294f60090369dd28979de4976c44aaf7d. CPU/Auto GPU probe, high quality target, tối ưu peak và khung tĩnh, kiểm stream, ghi số liệu render, pipeline regression + benchmark ngắn Full HD/2K/4K, 4K động và FHD dài 4 phút. Bản RC kỹ thuật chờ Anh Tri nghiệm thu Windows máy thật, GPU, nhạc thật, MV 4K dài và thẩm mỹ. Không merge nhánh ổn định hay gắn tag stable trước khi nghiệm thu.


## S17 · Professional MV Templates & Branding

Kế thừa S16 commit aca45921a6aad8c6d5e39f0e779841268b1b7f0e. 8 recipe, 3 layout/tỷ lệ, phối màu LYRAVONA, mẫu riêng, trao đổi tệp không chứa media. Hồi quy giữ schema S16. Bước kế S18 Render Quality & Performance (Full HD/2K/4K, log thời gian, kiểm tra A/V sync, nghiệm thu Windows vật lý).


## S16 · Advanced Typography & Text Animation

Kế thừa S15 commit 708b68af7d334a05be9b79918ed274cca6b868f0. 6 preset, 20 animation vào, typography theo lớp, TriTon/6. Kiểm tra parity JS/Python, snapshot và MP4; chưa nghiệm thu Windows vật lý. Tiếp theo S17 Templates & Branding.

## S15 · Advanced Lyrics Editor

Kế thừa S14 commit 8629a0e3a6ca282d35531c4e3cd5bc6b2a01269e. Editor dòng lời và mốc được tách draft, import, tap, kéo mốc, shift và undo. Giữ cue schema hiện có. Vẫn cần nghiệm thu bài thật và Windows vật lý. Tiếp theo S16 Typography và 20 text animation.

## S14 · Advanced Audio Visualizer

Kế thừa S13 commit 8b88b51a12ab33c5bbbaf8f13fb09e892d2b0bc2. Registry 16 kiểu, nguồn đo và inspector, preview/native export dùng cùng dữ liệu, lưu TriTon/5. Một lớp visualizer mỗi bản thu; nghiệm thu bài thật/Windows vật lý và hiệu năng 4K dài còn ở S18. Tiếp theo S15 Lyric Editor (nhập, chỉnh sửa và đồng bộ).

## S13 · Motion & Animation

Kế thừa S12 commit 3facc35bdcd345431858a6b48b0fd54ca6e9e8ed. Animation V1 thêm 32 keyframe nền, 4 preset, 3 easing, fade lớp và dip đen/trắng ảnh; lưu TriTon/4. Crossfade thật, keyframe toàn lớp, curve tuỳ chỉnh, nhiều clip và GPU còn mở. Tiếp theo S14 visualizer.

## S12 · Background & Video

Kế thừa S11 commit 245dfd57ce1caf0777b7ae4c84451592707727f8. S12 thêm nguồn video và slideshow, preview giảm mẫu; phần transition, mixed clip và animation keyframe thuộc S13 hoặc sau. Giữ nghiệm thu Windows vật lý và MV dài ở S18.

## Advanced MV Designer V2.0

| Sprint | Phạm vi |
| --- | --- |
| S11 | Model lớp/timeline, thao tác, inspector và preview/render cơ sở |
| S12 | Nền ảnh/video, slideshow, trim và loop |
| S13 | Keyframe, chuyển động, transitions |
| S14 | 16 audio visualizer |
| S15 | Lyric editor, tap-to-sync, timeline và sửa hàng loạt |
| S16 | Typography, 20 text animations |
| S17 | Templates, branding |
| S18 | Render Full HD/2K/4K, ba tỷ lệ, MV dài và nghiệm thu Windows |

V2.0 production chỉ sau khi người dùng nghiệm thu output MV thực tế. V3 AI sync/storyboard/analysis là hướng sau V2.

**Mục tiêu hiện hành** · [v13.2](PROJECT_MASTER_SPEC.md) ổn định ứng dụng desktop trên Windows. Các phiên bản sau là đề xuất để xác định thứ tự đầu tư. Chưa ấn định ngày phát hành.

## v13.2

| Chặng | Kết quả có thể kiểm chứng | Trạng thái |
| --- | --- | --- |
| 1. Lưu mốc v13.1 | Nhánh khôi phục cùng commit với dev lúc bắt đầu | Đã tạo |
| 2. Khởi tạo nhánh và tài liệu | Có thể xem phần thay đổi tài liệu tách biệt với mã gốc | Đã tạo |
| 3. Khôi phục gói chạy | Có test bắt lỗi thiếu package, ZIP chạy ngoài cây nguồn và CI phát hiện 0 test | Đã kiểm tra cục bộ, chờ Windows |
| 4. Ổn định thao tác dựng | Đọc tệp hợp lệ, xử lý lỗi, lưu cấu hình, xuất bốn độ phân giải không ghi đè | Đã thử bằng dữ liệu im lặng, chờ kiểm tra đồng bộ |
| 5. Nghiệm thu | Bằng chứng Windows T01–T12 ứng với commit ứng viên và ghi chú phát hành | Chưa làm |

## Hướng mở rộng

| Phiên bản dự kiến | Trọng tâm | Kết quả dùng để quyết định bước kế tiếp |
| --- | --- | --- |
| v14.0 | Danh mục, tài sản và phục hồi | Tìm lại bài, master, lời và bìa sau khi chuyển máy. MS-05, MS-06, MS-10. |
| v15.0 | Dựng đa định dạng và duyệt | Một master cho ra video ngang và 4:5. Truy được quyền và bản duyệt. MS-07, MS-08. |
| v16.0 | Lời và karaoke | Thử nhập LRC, xem trước, đo sai lệch thời gian trước khi mở rộng MS-12. |
| v17.0 | Hỗ trợ lập kế hoạch MV bằng AI | Thử danh sách cảnh có liên kết tài sản và xác nhận của người dựng. |
| v18.0 | Phát hành và theo dõi | Quản lý lịch, URL và số liệu theo từng kênh. MS-09, MS-11. |
| v19.0 | Phối hợp tác vụ AI | Chỉ thử tự động hóa những bước có thể kiểm tra đầu vào, kết quả và lịch sử duyệt. |

## Bài thử xuyên suốt

Dùng một bài thử có hai bản thu. Chọn bản thứ hai làm master, dựng hai định dạng, sửa riêng bản Facebook và giữ nguyên bản YouTube. Thử chặn lịch khi thiếu quyền trên một kênh. Khôi phục dự án ở thư mục khác và truy ngược từ mã bài đăng giả lập đến bản master cùng người duyệt. Không cần đăng nội dung thật cho bài thử này.

Chi tiết công việc trong [backlog](BACKLOG.md).
