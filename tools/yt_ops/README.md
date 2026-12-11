# YouTube 3-Channel Operations Toolkit (`tools/yt_ops`)

Bộ công cụ tự động **Upload theo lịch (YouTube Studio Schedule)**, **ghim Pinned Comment** và **theo dõi số liệu hằng ngày** cho 3 kênh Nhật Bản (`CH01 Tâm lý`, `CH02 Tài chính`, `CH03 Lịch sử`).

Shorts CH04 dùng [uploader riêng theo manifest](CH04.md): `yt_shorts_upload.py` qua Studio hoặc `ch04_shorts_upload.py` qua API để hẹn giờ.

---

## 1. Thiết Lập 3 Chrome Profile (Chỉ làm 1 lần)

Các profile lưu tách biệt ngoài repo tại `%LOCALAPPDATA%\yt-studio-profiles\ch01..ch03`.

```powershell
# Tạo 3 thư mục profile
python d:\html-video\tools\yt_ops\yt_profiles.py init

# Mở từng Chrome sạch (KHÔNG có cờ automation) để bạn đăng nhập tay vào đúng kênh
python d:\html-video\tools\yt_ops\yt_profiles.py login ch01
python d:\html-video\tools\yt_ops\yt_profiles.py login ch02
python d:\html-video\tools\yt_ops\yt_profiles.py login ch03
```

**Lưu ý khi đăng nhập:**
1. Chuyển giao diện YouTube Studio sang **English** (bấm Avatar góc trên phải → *Language* → *English (US)*).
2. Sau khi thấy trang Dashboard của YouTube Studio, **đóng cửa sổ Chrome đó lại**.
3. Chạy lệnh xác nhận & tự khóa `channel_id` chống đăng nhầm kênh:

```powershell
python d:\html-video\tools\yt_ops\yt_profiles.py verify all --bind
```

---

## 2. Upload Video Theo Lịch (`yt_upload.py`)

Tool đọc MP4, thumbnail và `youtube_metadata.md` trong thư mục tập. Dùng `--video` để chọn đúng bản xuất đã duyệt khi thư mục có nhiều bản. Script áp dụng ngôn ngữ và danh mục video khi các trường đó được khai báo trong `upload_defaults` của kênh.

```powershell
# 1) Thêm tập vào hàng đợi upload (giờ VN, hệ thống sẽ hẹn YouTube Studio Schedule đúng giờ này)
python d:\html-video\tools\yt_ops\yt_upload.py add `
  --channel ch02 `
  --episode "d:\html-video\outputs\ch02-jp-finance\ep01-asset-500man-power-6m" `
  --publish-at "2026-11-23 17:00"

# 2) Xem hàng đợi
python d:\html-video\tools\yt_ops\yt_upload.py list

# 3) Chạy thử kiểm tra kênh & file (KHÔNG bấm Schedule)
python d:\html-video\tools\yt_ops\yt_upload.py run --dry-run

# 4) Upload thật & hẹn giờ Schedule trong YouTube Studio
python d:\html-video\tools\yt_ops\yt_upload.py run

# 5) Đăng & ghim Pinned Comment cho các video đã chuyển sang Public
python d:\html-video\tools\yt_ops\yt_upload.py pin-comments
```

---

## 3. Theo Dõi Hằng Ngày (`yt_tracker.py`)

Hệ thống kết hợp **YouTube Data API v3** + **YouTube Studio Analytics** (Impressions, CTR, AVD, 0:30 Retention, % Browse, Suggested Sources), lưu lịch sử vào `d:\html-video\outputs\reports\daily_snapshots.jsonl` và xuất báo cáo `d:\html-video\outputs\reports\daily-YYYY-MM-DD.md`.

Các mốc trong `targets` của từng kênh dùng để đọc số liệu trong báo cáo. Quyết định thay đổi nội dung hoặc cách dựng dựa trên dữ liệu của đúng video và series.

```powershell
# Chạy full (API + YouTube Studio 3 profile)
python d:\html-video\tools\yt_ops\yt_tracker.py

# Chạy nhanh chỉ qua YouTube API (không mở Chrome)
python d:\html-video\tools\yt_ops\yt_tracker.py --api-only
```

Tên lịch từng dùng trong Antigravity là `YouTube 3-Channel Daily Tracker` (22:00 giờ Việt Nam). Kiểm tra cấu hình thực tế trước khi dựa vào lịch này.

## 4. Phân tích theo kênh (`workflow_daily_3ch.py`)

Chạy script qua `run_workflow` của Antigravity. Script đọc snapshot, số liệu và hồ sơ tập hiện có, rồi lưu JSON theo kênh tại `outputs/reports/channel-reviews/<channel>/<timestamp-UTC>.json`. Mỗi nhận định gắn với video và series đã xác định. Khi chưa biết series, đề xuất chỉ áp dụng cho video được phân tích.

Báo cáo ghi quan sát, đề xuất cải thiện và kết quả đọc thử nghiệm để người vận hành xem xét. Việc sửa metadata, thumbnail, bình luận, lịch hoặc tài liệu sản xuất dùng quy trình riêng theo phạm vi được giao.
