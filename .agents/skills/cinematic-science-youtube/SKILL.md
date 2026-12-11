---
name: cinematic-science-youtube
description: Produce or revise original faceless long-form science explainers for YouTube in HyperFrames using the approved Cinematic Illustrated Science v2 direction. Covers What If, space and physics episodes, pilots, motion and narration revisions, and video packages ready to upload. Route standalone metadata, Shorts, and YouTube account operations to their dedicated workflows.
---

# Cinematic Science for YouTube

Sản xuất video khoa học kể bằng voice-over và chuyển động giải thích. Chuẩn tham chiếu là demo v2 **What If Earth Stopped Spinning?** đã được người dùng duyệt. Ưu tiên What If, Space & Universe và Existential Science. Mặc định dùng lời dẫn và chữ trên hình tiếng Anh, bố cục ngang 1920×1080, 30 fps. Tập dài nhắm khoảng 10 phút. Dùng ngôn ngữ, tỷ lệ và runtime người dùng giao khi khác mặc định.

## Chọn phạm vi

- **Demo hoặc pilot**. Dựng phần được yêu cầu và giao bản xem. Với format mới, dùng một đoạn đại diện để kiểm tra ngôn ngữ hình ảnh, nhịp thoại và render. Khoảng 30 giây phù hợp cho thử nghiệm tập trung hoặc sửa nhịp, 60–90 giây phù hợp cho pilot thử một mạch kể. Dùng pilot như bước kiểm nội bộ khi người dùng giao trọn tập, hoặc dừng ở đó khi họ yêu cầu duyệt trước.
- **Tập hoàn chỉnh**. Từ nghiên cứu đến MP4 đã kiểm và bộ tài liệu đăng. Nếu đã có chủ đề, bản duyệt hoặc tài sản, tiếp tục từ chúng. Lập kế hoạch quanh 1.300–1.500 từ, 45–60 cảnh chính và 120–180 nhịp thị giác cho khoảng 10 phút. Điều chỉnh theo bản đọc thực tế và độ phức tạp. Một cảnh chính có thể gồm nhiều shot.
- **Chỉnh bản hiện có**. Xác định phiên bản và mốc cần sửa. Đọc timeline, quyết định đã duyệt và phản hồi trước khi thay đổi. Xuất bản xem mới có tên phiên bản để dễ so sánh. Khi người dùng khóa hình, căn lại lời trên track giọng theo các điểm cắt hiện có. Ưu tiên chỉnh file thoại gốc để giữ nội dung và chất giọng. Khi họ yêu cầu thay hình hoặc thay thời lượng, điều chỉnh đúng phạm vi đó.

Trong workspace có `AGENTS.md`, áp dụng tài liệu theo phạm vi. Quy tắc riêng của một kênh chỉ áp dụng khi tập thuộc kênh đó. Dùng skill HyperFrames và HyperFrames CLI đang có để dựng, kiểm tra và render. Dùng Motion Design cho phối cảnh và choreography, HyperFrames Registry khi cần tra effect hoặc component có tên, và Media Use khi cần nguồn hoặc nhà cung cấp media qua quy trình đó. Dùng launcher mà skill HyperFrames hiện hành chỉ định. Quy trình này dựa trên composition tự dựng từ demo v2 và chạy độc lập với template Pro. Khi người dùng chọn template chính thức, áp dụng quy trình xác thực của template đó.

## Sản xuất

1. **Xác lập câu hỏi và bằng chứng**. Tìm nguồn gốc cho các khẳng định chính. Chốt cơ chế khoa học sẽ giải thích, giả định nào làm thí nghiệm tưởng tượng hoạt động và giới hạn nào phải thể hiện trong hình. [Nghiên cứu đến bản dựng](references/production.md)
2. **Viết lời và dựng theo tiếng**. Mở bằng hiện tượng cụ thể, cho người xem thấy hệ quả sớm và khép câu hỏi. Tạo hoặc nhập voice-over, đo audio thật, rồi gắn điểm nhấn hình và điểm cắt vào cụm từ có nghĩa. Giữ giọng ở track riêng. Chạy [công cụ đo khoảng nghỉ](scripts/check_voice_gaps.py) sau khi ráp thoại và sau lần chỉnh nhịp cuối. [Cách đặt nhịp và đọc kết quả](references/production.md#lời-dẫn-và-nhịp-cắt)
3. **Đổi cách thể hiện khi ý thay đổi**. Dùng một dấu hiệu thị giác nối cảnh, như vạch xích đạo nối quả địa cầu với bản đồ. Chuyển giữa góc nhìn, tỉ lệ, lớp cắt, so sánh và mô phỏng để chuyển động thể hiện nguyên nhân, quá trình hoặc khác biệt mà lời đang nhắc. Tránh giữ một vật thể làm chủ thể cho nhiều ý liên tiếp khi đổi góc nhìn có thể giải thích tốt hơn. [Ngôn ngữ hình ảnh và 12 loại cảnh](references/visual-language.md)
4. **Dựng và kiểm chứng**. Tách theo cảnh hoặc chương, dùng timeline có thể seek và media cục bộ. Đồng bộ màu, cỡ chữ, vị trí vật thể ở điểm nối. Chạy lint, browser check và snapshot theo CLI hiện hành. Mở xem cả phần mở, sát hai phía điểm cắt, biến đổi chính giữa chừng và cảnh cuối. Đối chiếu motion với lời và đo mix trên tệp render. Xác minh độ dài, hình và tiếng của MP4 trước khi giao. [Kiểm tra và dựng](references/production.md#kiểm-tra-và-xuất)
5. **Chuẩn bị đăng**. Tạo thumbnail, phụ đề và metadata khi người dùng giao gói hoàn chỉnh. Giữ bằng chứng, nguồn asset và credit trong hồ sơ tập. Chỉ thực hiện upload, đặt lịch hoặc công khai khi người dùng giao thao tác đó cho video và kênh đã xác định. [Bản bàn giao YouTube](references/youtube-delivery.md)

Mở [mẫu v2 đã duyệt](references/approved-demo-v2.md) khi cần đối chiếu nhịp, tính liên tục giữa cảnh hoặc chất liệu hình ảnh. Lấy mẫu v2 làm chuẩn dựng. Chọn hình minh họa, tỉ lệ thời lượng và cơ chế riêng cho từng chủ đề.

