# Cài đặt một lần

## 1. Tài khoản

- TikTok: chuyển sang tài khoản doanh nghiệp để Buffer tự đăng được.
- Instagram: chuyển sang tài khoản doanh nghiệp hoặc nhà sáng tạo.
- YouTube: có kênh và đã xác minh số điện thoại.
- Buffer: tạo tài khoản miễn phí, nối TikTok và Instagram, rồi kết nối Buffer với Claude.

## 2. Google (YouTube và Drive)

1. Mở https://console.cloud.google.com và tạo dự án mới bằng tài khoản Google giữ kênh YouTube.
2. Bật ba API: YouTube Data API v3, YouTube Analytics API, Google Drive API.
3. Ở phần đối tượng người dùng (Audience), chọn **Personal**. Chế độ này chỉ cho chính tài khoản đó dùng và không bắt đăng nhập lại sau 7 ngày. Lựa chọn không đổi lại được trong cùng dự án.
4. Tạo OAuth Client ID, loại **Desktop app**, tải tệp JSON.
5. Đổi tên thành `client_secret.json`, đặt vào `%LOCALAPPDATA%\kenh-video\`. Không gửi tệp này cho ai và không đưa lên GitHub.

## 3. Trên máy Windows

Chạy trong thư mục kho này:

```powershell
py -m venv .venv
.venv\Scripts\pip install -r cong_cu\requirements.txt
.venv\Scripts\python cong_cu\kenh.py dang-nhap
```

Lần lưu Drive đầu tiên sẽ tạo thư mục "Video thành phẩm" ở Drive của bạn. Bạn có thể kéo nó vào thư mục dự án.

## 4. Skill nên cài

```powershell
npx skills add mvanhorn/last30days-skill -g
npx skills add blader/humanizer -g
```

`last30days` cần Python 3.12 trở lên và `yt-dlp`.
