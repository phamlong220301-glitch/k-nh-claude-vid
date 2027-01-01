---
name: quy-trinh-tuan
description: Chạy quy trình video hằng tuần của kênh, gồm chốt số liệu 7 ngày, chọn đề tài, làm 15 video, hẹn giờ đăng, lưu Drive và dọn máy. Dùng khi người dùng nói "chạy tuần này", "làm lô video", "báo cáo tuần", "đăng lô đã duyệt" hoặc "dọn máy".
---

# Quy trình tuần

Bảng theo dõi trên Google Sheets là nơi ghi mọi trạng thái. Link nằm trong ghi chú của dự án; không có thì hỏi.
Chạy công cụ bằng `python cong_cu/kenh.py <lệnh>` trên máy có video. Cài đặt: `docs/CAI_DAT.md`.

Năm phần dưới đây chạy riêng được. Mỗi lần chỉ làm phần được yêu cầu.

## 1. Chốt số liệu (thứ Hai)

1. Chạy `so-lieu-youtube`. Lấy số liệu TikTok và Instagram của từng bài qua kết nối Buffer.
2. Ghi vào trang **Số liệu**, cột A đến H, mỗi video và nền tảng một dòng, số cộng dồn. Ngày đo cách lần trước đúng 7 ngày. Ô không lấy được thì để trống và nói rõ, không điền số 0.
3. Không ghi vào cột I đến L: đó là công thức.
4. Thêm ngày đo vào cột A của trang **Theo tuần**, rồi viết cột Nhận xét và Việc cho tuần tới.
5. Nhận xét nêu con số. Dưới 10 bài hoặc chênh ít thì ghi "chưa đủ để kết luận".

## 2. Chọn đề tài

1. Xem 5 video tăng nhiều nhất và 5 video tăng ít nhất: câu mở đầu, độ dài, loại chuyện, giờ đăng.
2. Dùng `last30days` tìm chuyện đang được bàn. Chỉ dùng nguồn không cần khoá API trả phí.
3. Ghi vào trang **Ý tưởng**, mỗi ý kèm lý do và link. Chọn 15 ý: 10 theo kiểu đang chạy tốt, 5 thử kiểu mới. Đánh dấu 5 ý cho YouTube: chuyện có nguồn chắc và cách kể khác nhau rõ nhất.
4. Không sao chép video người khác. Học cách mở đầu và nhịp, viết câu chuyện riêng.

## 3. Làm video, mỗi đợt 5 cái

1. Tra ít nhất hai nguồn cho mỗi chuyện. Video gắn nhãn "TRUE STORY" thì từng câu phải có nguồn. Chuyện còn tranh cãi thì nói là truyền thuyết.
2. Viết lời, rà bằng `humanizer`, rồi dựng bằng bộ Remotion sẵn có.
3. Các video trong một lô phải khác nhau về câu mở đầu, bố cục và cách kể. YouTube không trả tiền cho nội dung trông như sản xuất hàng loạt.
4. Kiểm tra ảnh từng cảnh, phụ đề, âm lượng. Claude không nghe được, nên nhờ người dùng nghe.
5. Thêm dòng vào trang **Video** với trạng thái "Chờ duyệt", cột **Đăng YouTube** ghi "Có" cho đúng 5 video mỗi tuần, còn lại "Không". Giữ mã nguồn và lời đọc trong kho.

## 4. Đăng lô đã duyệt

Chỉ đăng video có trạng thái **Đã duyệt** do người dùng chọn. Không tự đổi trạng thái này.

1. `len-drive V11 "<tệp>"`, rồi ghi link, MD5 vào trang Video. Video có cột Đăng YouTube là "Không" thì chạy thêm `chon-nen-tang V11 TikTok Instagram`. Ô trống thì hỏi, không tự đăng YouTube.
2. Chỉ với video "Có": `len-youtube V11 --tieu-de "..." --mo-ta "..." --the "a,b" --gio 2027-01-12T07:00:00+07:00`. Chỉ thêm `--cho-tre-em` khi người dùng đã chọn cho video đó.
3. TikTok và Instagram: tải video lên Buffer bằng `upload_asset` (truyền `file`, rồi PUT tới `uploads.buffer.com`), chờ `list_assets` báo `ready`, sau đó `create_post` với `customScheduled` và `automatic`. Instagram dùng loại `reel`. Một tệp đã tải dùng được cho cả hai kênh. Gói miễn phí giữ tối đa 10 bài chờ mỗi kênh, nên nạp 8 bài thứ Hai, 7 bài thứ Năm.
4. Ghi mỗi nền tảng của video một dòng vào trang **Đăng bài** với trạng thái "Đã hẹn". Sau giờ đăng, mở link kiểm tra rồi mới đổi thành "Đã đăng" và chạy `ghi-dang V11 TikTok <link>` cho từng nền tảng.
5. Bài lỗi: ghi "Lỗi" cùng lý do. Kiểm tra bài đã lên chưa trước khi gửi lại.

## 5. Dọn máy

1. Chạy `don-may --goc "<thư mục Kết quả>" --bo-nho-tam "<...>/remotion-tmp"` để xem trước.
2. Báo danh sách và dung lượng. Chạy lại với `--xoa` khi người dùng đồng ý, hoặc đã cho phép dọn tự động.
3. Lệnh chỉ xoá video có bản trùng khớp trên Drive và đã đăng đủ các nền tảng đã chọn cho nó (mặc định là cả ba). Không tự xoá bằng cách khác.
4. Ghi ngày xoá vào trang Video. Không xoá mã nguồn, lời đọc, bộ dựng hay video tham khảo.
