# Flow MCP: kết nối và tạo media

Server `../../tools/flow_mcp_server.py` dùng giao thức MCP qua stdio, là cầu nối tới rev-flow HTTP. Mặc định `REV_FLOW_URL=http://127.0.0.1:4000`, `REV_FLOW_ROOT=D:\Dev\rev-flow`; có thể thay bằng biến môi trường. Cần Python, rev-flow đang chạy, browser/profile Flow đã đăng nhập và FFmpeg trong PATH nếu chuẩn hóa video. Cấu hình này phụ thuộc máy, không giả định đã có trong harness.

## Kết nối

Đăng ký MCP server stdio bằng cơ chế cấu hình của harness. Ví dụ hình dạng cấu hình JSON (đường dẫn và schema chính xác tùy client):

```json
{
  "mcpServers": {
    "flow-media": {
      "command": "python",
      "args": ["D:\\html-video\\tools\\flow_mcp_server.py"]
    }
  }
}
```

Khởi động lại hoặc tải lại cấu hình theo client, phát hiện tool và gọi `flow_status` để kiểm tra bridge, pool và tùy chọn model. Nếu thiếu tool, kiểm tra Python, đường dẫn, server rev-flow và trạng thái browser; không đoán rằng tài khoản hoặc credits còn sẵn. Không dùng trực tiếp test `outputs/_lab-flow-mcp-test/test_mcp_e2e.py` để kiểm tra kết nối: test đó tạo video thật.

## Các tool và tác động

| Tool | Chức năng |
| --- | --- |
| `flow_status` | Trạng thái, account pool, danh mục model; không tạo media. |
| `flow_generate_image` | Tạo ảnh từ prompt; hỗ trợ ảnh tham chiếu và `output_path`. |
| `flow_image_to_video` | Tạo clip từ `frame_path`, có thể dùng `last_frame_path`. |
| `flow_text_to_video` | Tạo clip từ prompt; backend có thể tạo ảnh đầu vào tự động. |
| `flow_extract_last_frame` | Trích frame cuối để nối tiếp, không tạo clip mới. |

**Các tool tạo media của MCP mặc định `dry_run=false` và gửi `confirm=true`; có thể tiêu credit.** Khi chỉ kiểm tra, truyền rõ `dry_run: true` và đọc kết quả; không coi dry-run là xác nhận generation thực sự thành công. Ngược lại `python tools/video_assets.py image` mặc định dry-run, `--confirm` mới tạo thật. Không tự sinh số lượng lớn ngoài phạm vi việc được giao; kiểm tra model, số lượng và kết quả trước khi tiếp tục. Nếu có lỗi, đọc message, kiểm tra trạng thái và tránh lặp lại job mù quáng.

Prompt ảnh cần nêu chủ thể/hành động, bối cảnh, bố cục, ánh sáng, phong cách, tỷ lệ, vùng an toàn cho chữ và ảnh tham chiếu nếu cần; không yêu cầu AI giả tạo chứng cứ. Prompt motion cần nêu chuyển động chủ thể, camera, tốc độ, điểm đầu/cuối và tính liên tục. Lưu đường dẫn output trong thư mục tập; xem ảnh và các frame đầu/giữa/cuối clip trước khi sử dụng. Đối chiếu với yêu cầu của cảnh, tài liệu series và [tiêu chuẩn hình ảnh](media-standards.md).

Khi `normalize_hyperframes=true` (mặc định), server dùng FFmpeg scale/crop thành 1920×1080 cho 16:9 hoặc 1080×1920 cho 9:16, 30 fps, H.264, GOP 15, yuv420p và bỏ âm thanh. Xem lại bố cục sau crop, xác minh codec/thời lượng bằng `ffprobe`; giữ file nguồn nếu cần âm thanh hoặc khung hình khác. Trường `remove_watermark` tồn tại trong server: chỉ sử dụng media phù hợp quyền và điều khoản áp dụng; không giả định thao tác đó cấp quyền sử dụng.
