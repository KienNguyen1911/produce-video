# Workflow sản xuất và vận hành

Đọc cùng [AGENTS.md](../../AGENTS.md) và [quy tắc sản xuất](../../outputs/production_lessons/PRODUCTION_RULES.md). Đối chiếu yêu cầu của tập, tài liệu đã duyệt của series và `CHANNEL_PLAN.md` nếu có. Chọn các bước và đầu ra cần cho công việc được giao.

## Sản xuất theo tập

1. **Xác định hướng kể.** Chốt người xem, mục tiêu, dạng nội dung và phương tiện thể hiện chính. Đối chiếu nguồn nếu có khẳng định thực tế. Khi cần nghiên cứu YouTube, xem `tools/yt_research.py --help` và xác minh ngày của dữ liệu.
2. **Kịch bản và lời đọc.** Giữ lời thoại rõ ý, phù hợp ngôn ngữ và giọng của series. Nghe một lượt ở nhịp dự kiến, kiểm phát âm và chỗ ngắt. Nếu có TTS, xem `tools/video_assets.py tts --help` hoặc dùng công cụ đã chọn.
3. **Hình, tư liệu và dựng.** Chọn media theo vai trò trong cảnh và kiểm quyền sử dụng. Dùng storyboard, beat map hoặc tách chương khi giúp kiểm soát tập. Đọc [tiêu chuẩn hình ảnh](media-standards.md), [hướng dẫn HyperFrames](hyperframes.md) nếu dựng bằng HyperFrames và [hướng dẫn Flow](flow-mcp.md) nếu dùng Flow.
4. **Âm thanh và kiểm duyệt.** Kiểm độ rõ lời, nhạc, hiệu ứng, thời điểm cắt và các thông số được yêu cầu. Xem bản dựng ở các đoạn đại diện và đoạn dễ lỗi. Dùng contact sheet, rubric hoặc đánh giá độc lập khi phù hợp với tập.
5. **Bàn giao và xuất bản.** Xác minh bản preview hoặc file đã xuất theo phạm vi được giao. Nếu cần gói đăng, đối chiếu title, mô tả, thumbnail, phụ đề và chapters khi có. Chỉ thao tác YouTube khi người dùng giao phần việc đó. [Hướng dẫn vận hành YouTube](youtube-operations.md)

## Lời thoại và transcript

- Mở bằng một chi tiết, tình huống hoặc câu hỏi hợp với cách kể của series. Giữ tiến triển giữa các đoạn qua hành động, quan sát, dữ kiện hoặc hệ quả.
- Với nội dung thực tế hoặc What If dựa trên kiến thức thực, diễn đạt đúng phạm vi của nguồn và của giả định. Với lời Nhật, các cụm như `この実験では` hoặc `この条件で試算すると` có thể làm rõ giới hạn ngay trong câu thoại.
- Khi dùng lời Nhật, đọc thử để kiểm người nghe theo kịp chủ thể, hành động và đơn vị. Chọn lối nói theo giọng đã duyệt của series. Nếu cần bản dịch, giữ ý nghĩa, con số và mức độ chắc chắn giữa các ngôn ngữ.
- Tệp như `script_beats.json`, `transcript_vi.md` và `timing_manifest.json` phục vụ quy trình của từng series. Căn phụ đề theo audio thực tế và kiểm các điểm cắt chịu ảnh hưởng khi thay lời đọc.

## Quy trình riêng và bài học

- Với format Shorts chuyện đời thường của CH04 đã dùng, hoàn thiện transcript, tạo TTS MP3 và đo thời lượng trước khi lập micro-beat. Sau đó chọn tư liệu theo beat và dựng HyperFrames. Dùng thứ tự đã duyệt của series nếu format được thay đổi.
- Ghi bài học theo video và series đã quan sát. Một thử nghiệm của một tập có thể trở thành đề xuất cho chính series đó khi có đủ dữ liệu để đánh giá.
- Xác minh lịch và phạm vi của automation trước khi chạy. Tài liệu vận hành của từng kênh là nơi lưu mốc lịch và quy trình đã được giao.
