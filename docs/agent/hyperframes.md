# HyperFrames: dựng, kiểm tra và bàn giao

Trước khi tạo, sửa, animate hoặc render, đọc `../../.agents/skills/hyperframes/SKILL.md`, `hyperframes-cli/SKILL.md` và reference theo tác vụ. Tìm named effect/transition trong `hyperframes-registry` trước khi tự dựng; đọc `media-use` cho media, xử lý hình/âm thanh. Skill được cài cho harness hiện tại quyết định launcher; không mặc định script `npm` hoặc `npx` của dự án mẫu tương thích với mọi môi trường.

## Cấu trúc và nguyên tắc

- `index.html` là composition gốc. Dùng `compositions/` khi cần tách cảnh hoặc chương, `assets/` cho media và font, `beatmaps/` nếu series cần bản nhịp dựng. Với dự án có sẵn, đọc timeline và thay đổi gần đây trước khi sửa.
- Timed element cần `class="clip"`, `data-start` và `data-duration`; đăng ký timeline GSAP paused theo `window.__timelines` và `data-composition-id`. Timeline phải xác định được trạng thái ở mọi thời điểm seek; tránh thời gian thực, random không seed, timer và fetch khi render.
- Dùng đường dẫn asset tương đối; giữ nội dung chỉnh sửa được. Font ngoài bộ hỗ trợ cần `@font-face`; đặt chữ và nội dung chính trong safe area theo skill. Không tự điều khiển play/pause/seek media trong composition.
- Âm thanh theo contract trong skill: audio riêng phải có ID; B-roll im lặng đánh dấu muted; không giả định video đã chuẩn hóa còn audio. Cân chỉnh theo timing thật.

## Vòng làm việc

1. Xác định tỷ lệ khung hình, độ phân giải và fps theo yêu cầu của tập và nơi bàn giao.
2. Bố trí asset và chọn cách tổ chức timeline theo độ phức tạp. Nếu tự động chia shot, kiểm nhịp và điểm nối trên timeline cuối. Xem [tiêu chuẩn hình ảnh](media-standards.md).
3. Chạy lint và `check --json` bằng launcher của skill hiện hành. Sửa lỗi, xem cảnh báo và kiểm mẫu thực tế. Dùng kiểm tra bổ sung như sweep Canvas khi kỹ thuật của tập cần đến.
4. Mở xem các khung hình và đoạn phát đại diện cho timeline. Tập trung vào điểm cắt, chữ cần đọc, chuyển động mang nghĩa và cảnh dễ lỗi. Kiểm hình lẫn tiếng và dùng rubric của series nếu có.
5. Khởi chạy preview nền bằng launcher của skill, xác minh URL và trạng thái trước khi giao. Nếu có yêu cầu render hoặc workflow đã cho phép, render sau khi kiểm định; kiểm tra file không rỗng, codec, độ dài bằng `ffprobe` và xem frame giải mã. Không mặc định preview tương đương render thành công.

Một số dự án mẫu có `AGENTS.md` riêng và pin phiên bản CLI; đọc nó trong phạm vi dự án đó và kiểm tra xung đột. Không tự nâng cấp CLI, xóa lịch sử `.hyperframes`, ghi đè bản đã duyệt hoặc dừng preview của người dùng tùy tiện.
