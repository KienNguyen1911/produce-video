# Browser và vận hành YouTube

Tham khảo `../../tools/yt_ops/README.md`, `channels_config.json`, `browser_profiles.py` và `--help` của từng lệnh. Các lệnh dưới đây chạy từ gốc workspace trên Windows/PowerShell.

## Profile và đăng nhập

| Kênh | File mở browser | Profile | CDP |
| --- | --- | --- | --- |
| CH01 | `tools/yt_ops/login_ch01.cmd` | `%LOCALAPPDATA%\yt-studio-profiles\ch01` | `127.0.0.1:9221` |
| CH02 | `tools/yt_ops/login_ch02.cmd` | `%LOCALAPPDATA%\yt-studio-profiles\ch02` | `127.0.0.1:9222` |
| CH03 | `tools/yt_ops/login_ch03.cmd` | `%LOCALAPPDATA%\yt-studio-profiles\ch03` | `127.0.0.1:9223` |

Các file `.cmd` mở Chrome với profile riêng, CDP và YouTube Studio. Dùng browser/tool có thể kết nối CDP của harness, hoặc tiện ích Playwright hiện có; không giả định một browser MCP cụ thể đã được đăng ký. CDP có quyền điều khiển phiên đã đăng nhập: chỉ dùng cục bộ, không chia sẻ endpoint, cookie hay profile. Không đóng browser hoặc tab của người dùng tùy tiện.

```powershell
python tools/yt_ops/yt_profiles.py status
python tools/yt_ops/yt_profiles.py verify ch01 --json
```

`status` chỉ kiểm tra dấu hiệu file cookie và có thể tạo thư mục profile; không chứng minh phiên còn đăng nhập. `verify` mở/kết nối Chrome và kiểm tra ID; đọc kết quả từng kênh, không chỉ dựa vào exit code. Nếu chưa đăng nhập, cho người dùng tự đăng nhập. Phương án login sạch không bật CDP: `python tools/yt_ops/yt_profiles.py login ch01`; đóng cửa sổ login sau khi xong nếu cần chạy phiên có CDP. Nếu profile đã mở không có debugging và CDP không sẵn sàng, cần đóng đúng cửa sổ profile đó trước khi khởi chạy lại; tránh can thiệp cửa sổ khác.

Trước thay đổi YouTube, xác minh ID thực tế so với `channels_config.json`; dừng nếu sai hoặc chưa bind. `python tools/yt_ops/yt_profiles.py verify ch01 --bind` **ghi cấu hình** nếu ID còn trống: chỉ bind sau khi xác định đúng kênh, không thay ID để bỏ qua mismatch. Công cụ ưu tiên giao diện Studio tiếng Anh; selector có thể thay đổi. Nếu gặp đăng nhập lại, CAPTCHA hoặc 2FA, để người dùng thao tác.

## Hàng đợi và upload

Chỉ thực hiện khi người dùng đã giao thao tác tương ứng. Trước khi upload, kiểm tra kênh/ID, file MP4, thumbnail, metadata, lịch và múi giờ; không đưa `_draft-*` hay `_lab-*` lên kênh nếu chưa được yêu cầu rõ. Thời gian `--publish-at` là giờ Việt Nam.

```powershell
python tools/yt_ops/yt_upload.py list
python tools/yt_ops/yt_upload.py add --channel ch02 --episode "D:\html-video\outputs\ch02-jp-finance\epXX-example" --publish-at "YYYY-MM-DD HH:MM"
python tools/yt_ops/yt_upload.py run --channel ch02 --id <queue-id> --dry-run
python tools/yt_ops/yt_upload.py run --channel ch02 --id <queue-id>
```

`add` ghi `upload_queue.json` và có thể thay mục trùng ID. `run --dry-run` kiểm tra bundle, đăng nhập và kênh, không thực hiện toàn bộ luồng upload; không xem đó là bằng chứng upload sẽ thành công. `run` thật không có bộ lọc có thể xử lý **mọi mục queued**. Kiểm tra `--help`, chọn ID cụ thể, kiểm tra trước/sau, xác nhận video ID, visibility, lịch và múi giờ hiển thị trong Studio. Các thao tác `update-video`, `pin-comments` và `yt_setup_channel.py` cũng thay đổi bên ngoài; đọc `--help` và xác định phạm vi trước khi chạy. Bình luận chỉ được đăng khi việc gửi/đăng đã được yêu cầu hoặc cho phép.

## Theo dõi

`python tools/yt_ops/yt_tracker.py --api-only` dùng API; chạy không có cờ còn dùng Studio. Tracker ghi snapshot và báo cáo, vì vậy kiểm tra cấu hình và file đầu ra trước. Phân biệt trường thiếu dữ liệu với số 0, rồi đối chiếu ngày, múi giờ và tuổi video. Các mốc `targets` trong cấu hình dùng để theo dõi số liệu của từng kênh.

Chạy `workflow_daily_3ch.py` qua `run_workflow` của Antigravity để đọc dữ liệu và lưu đề xuất riêng cho từng kênh. Gắn đề xuất với video và series được quan sát. Việc áp dụng đề xuất trên Studio hay vào tài liệu sản xuất theo phạm vi được giao. Kiểm tra lịch thực tế trong harness trước khi dựa vào lịch cũ. [Hướng dẫn script và đường dẫn báo cáo](../../tools/yt_ops/README.md#4-phân-tích-theo-kênh-workflow_daily_3chpy)
