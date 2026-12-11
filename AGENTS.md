# Hướng dẫn cho AI làm việc trong dự án

Đây là workspace sản xuất video HTML/HyperFrames và vận hành nhiều kênh YouTube. Đọc file này trước khi làm việc. Đường dẫn bên dưới tính từ gốc workspace. Hướng dẫn trực tiếp của người dùng và quy tắc của harness luôn được ưu tiên khi có xung đột.

## Bắt đầu

1. Xác định yêu cầu, kênh, series, tập và phạm vi thay đổi. Kiểm tra file hiện có và trạng thái Git; không giả định file chưa được Git theo dõi có thể phục hồi.
2. Đọc tài liệu phù hợp trong bảng bên dưới. Với file hướng dẫn cụ thể hơn trong thư mục con, áp dụng thêm hướng dẫn đó trong phạm vi của nó.
3. Đọc `outputs/production_lessons/PRODUCTION_RULES.md` trước khi sản xuất video. Đối chiếu brief, tài liệu đã duyệt của đúng series và `CHANNEL_PLAN.md` nếu có. Áp dụng thông số và kỹ thuật riêng trong phạm vi series đã duyệt. Kiểm tra lại lịch, số liệu và trạng thái cũ trước khi hành động.
4. Kiểm tra kết quả thực tế, báo rõ những bước đã làm và chưa làm. Không khẳng định dịch vụ, lịch tự động, upload hay test đã thành công nếu chưa xác minh.

| Công việc | Bắt buộc đọc |
| --- | --- |
| Sản xuất hoặc sửa nội dung cho một kênh | `docs/agent/workflow.md` |
| Browser đã đăng nhập, YouTube Studio, upload hoặc analytics | `docs/agent/youtube-operations.md` |
| Kết nối Flow MCP, tạo ảnh hoặc video bằng Flow | `docs/agent/flow-mcp.md` |
| Tạo, sửa, preview hoặc render video HyperFrames | `docs/agent/hyperframes.md` và `.agents/skills/hyperframes/SKILL.md` |
| Lên hình, motion, âm thanh, B-roll hoặc thumbnail | `docs/agent/media-standards.md` |

## Đường dẫn quy ước cho bốn kênh Nhật Bản

| Kênh | Thư mục | Rig tham khảo nếu format dùng nhân vật |
| --- | --- | --- |
| CH01 tâm lý học | `outputs/ch01-jp-psychology/` | `focus-buddy` / Jun |
| CH02 tài chính | `outputs/ch02-jp-finance/` | `yohaku-buddy` |
| CH03 lịch sử | `outputs/ch03-jp-documentary/` | `koku-buddy` |
| CH04 Shorts chuyện đời thường | `outputs/ch04-jp-shorts/` | — |

- `tools/`: tiện ích TTS, Pexels, research, Flow MCP và YouTube. Đọc README và `--help` trước khi dùng.
- `characters/`: rig và tài nguyên nhân vật. Xem `_shared_library/` nếu series có kho tài nguyên riêng.
- `outputs/`: sản phẩm, bản nháp, nghiên cứu, báo cáo và dữ liệu vận hành. `epXX-*` là tập chính thức; `_draft-*`, `_lab-*` là bản thử, không tự đăng.
- `outputs/MASTER_PLAN.md`, `outputs/reports/KNOWLEDGE_BASE.md`, `outputs/reports/PLAYBOOK_LESSONS.md`: kế hoạch và bài học có thời điểm, kiểm tra tính hiện hành trước khi áp dụng.

## Nguyên tắc chung

- Chọn đúng skill theo loại công việc và đọc `SKILL.md` cùng reference liên quan; không giả định skill hay công cụ được cài trên mọi harness. Nếu thiếu, nêu rõ giới hạn và dùng phương án được phép.
- Lưu phát hiện hoặc thử nghiệm trong hồ sơ của tập, series hoặc báo cáo kênh có ghi rõ phạm vi áp dụng. Tài liệu trong `outputs/production_lessons/archive/` dùng để tra cứu lịch sử.
- Tôn trọng phạm vi người dùng giao: không đăng, sửa hoặc gửi nội dung ra ngoài nếu chưa được giao việc tương ứng; không tự mở rộng từ phân tích sang xuất bản. Không lặp lại yêu cầu xác nhận khi hành động đã được người dùng cho phép.
- Không in, sao chép hoặc đưa vào repo khóa API, cookie, profile trình duyệt và thông tin đăng nhập. Người dùng tự xử lý đăng nhập, mã xác thực và thử thách bảo mật.
- Không ghi đè sản phẩm, bản đã duyệt, cấu hình, hàng đợi hay tracking khi chưa kiểm tra. Giữ nguyên thay đổi sẵn có; tránh xóa file để dọn dẹp tùy tiện.
- Ưu tiên dẫn tới nguồn quy tắc gốc thay vì duy trì bản sao. Nếu tài liệu xung đột, kiểm tra phạm vi, thời điểm và yêu cầu cụ thể; báo điều chưa xác định, không tự nhận một quy trình đã được thực hiện.
