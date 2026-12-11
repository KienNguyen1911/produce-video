# Bàn giao YouTube

Dùng cho tập cần chuẩn bị đăng hoặc khi được giao đăng thật. Lấy thông tin từ đúng tập, bản MP4 được chọn và bản duyệt gần nhất.

## Gói để đăng

| Hạng mục | Kiểm trước khi giao |
| --- | --- |
| MP4 | Bản chốt đã xem và kiểm hình/tiếng. Mặc định ngang 1080p 30 fps, H.264 với AAC. Dùng thông số thay thế theo yêu cầu và khả năng của kênh. |
| Thumbnail | Tạo một hình 16:9, mặc định 1280×720. Cho thấy câu hỏi, quan hệ hoặc vật thể có thật trong nội dung. Kiểm ở kích thước nhỏ và vùng che thời lượng. Dùng skill thumbnail nếu sẵn có. |
| Subtitle | SRT theo đúng lời thực ở bản xuất. Kiểm sync, số liệu, từ riêng, câu bị cắt và toàn bộ mốc nằm trong runtime. Chữ minh họa trong cảnh và subtitle là hai đầu ra riêng. |
| Metadata | Tiêu đề và mô tả theo ngôn ngữ người xem, kèm nguồn, credit tài sản, và chapter từ timestamp trên master đã khóa nếu mạch kể có chương. Thêm tags khi có ích, và chuẩn bị thông tin về đối tượng, disclosure hay lịch khi được yêu cầu. |
| Hồ sơ | Project chỉnh sửa được, thoại, beat map hoặc script, claim/source và thông tin quyền sử dụng. Dẫn tới đúng phiên bản xuất để người khác dùng lại. |

Thumbnail và tiêu đề phải cùng hứa điều người xem thực sự thấy trong phần mở. Với giả định What If, dấu hiệu giả định phải rõ trên packaging. Chọn timestamp chapter từ file đã xuất. Kiểm các yêu cầu kỹ thuật, chính sách và năng lực upload hiện hành khi cần áp dụng, ưu tiên tài liệu chính thức. Giữa các lần sửa, kiểm lại bản MP4, thumbnail, SRT và metadata đều thuộc cùng phiên bản.

## Khi được giao thao tác đăng

Xác minh kênh đích bằng tên và channel ID, file cùng phiên bản, visibility, và thời gian/múi giờ nếu là lịch. Dùng connector hoặc workflow YouTube hiện có hỗ trợ thao tác đã giao. Trong workspace `D:/html-video`, đọc `docs/agent/youtube-operations.md` trước khi dùng Studio, browser đăng nhập hoặc công cụ upload của workspace. Với kênh mới, tìm kết nối khớp channel ID đã xác minh. Nếu còn thiếu kênh đích, quyền truy cập hoặc thông số đăng cần thiết, hoàn tất gói bàn giao và yêu cầu đúng thông tin còn thiếu trước khi gửi. Giữ nguyên cấu hình kênh và hàng đợi ngoài phạm vi.

Khi gửi một lệnh upload, giới hạn vào đúng video và kênh. Sau thao tác, đọc lại kết quả từ YouTube hoặc connector và ghi video ID, trạng thái, visibility và lịch tương ứng nếu có. Nếu thao tác báo timeout hoặc kết quả mơ hồ, tìm mục vừa tạo theo ID hoặc tên/kênh đã xác minh trước khi thử lại để tránh video trùng. Nếu quyền hoặc công cụ ngăn bước đăng, ghi rõ trạng thái và bàn giao gói đã kiểm.

