# Nghiên cứu đến bản dựng

## Câu hỏi, kịch bản và nguồn

Chốt một câu hỏi chính cùng kết luận người xem có thể kể lại. Đối với kịch bản giả định, nêu điều kiện thay đổi ngay khi nó ảnh hưởng kết quả. Giữ riêng bằng chứng quan sát được, suy luận từ mô hình và tình tiết giả định trong bảng nguồn. Nếu nhiều giả định cho kết quả khác nhau, nêu giả định đang dùng ở phần thoại hoặc ngay trên hình.

Một khung kể dễ triển khai đi từ khoảnh khắc gây tò mò, qua cơ chế quen thuộc, đến hệ quả khó đoán và lời giải cuối. Với tập khoảng 10 phút, dùng 8–12 hero shot như mức dự trù nếu kịch bản cần. Tránh kéo dài cảnh để đạt quota. Mỗi chương trả lời một phần câu hỏi, rồi mở ra chi tiết cần giải tiếp.

Tạo bảng `claims.md` hoặc bổ sung vào hồ sơ nghiên cứu đang dùng. Mỗi dòng ghi claim, loại claim, giá trị hoặc đơn vị, điều kiện, nguồn gốc và vị trí thoại/hình. Ưu tiên dữ liệu hoặc tài liệu gốc từ cơ quan khoa học, tổ chức nghiên cứu, bài báo hoặc giáo trình. Với phép tính từ nguồn, ghi công thức và phép làm tròn. Đối chiếu mô hình, bản đồ, chú giải và tỷ lệ ngay cả khi lời thoại đúng. Đặt credit cạnh asset có giấy phép thay vì dồn việc xác minh quyền sử dụng đến phút cuối.

## Lời dẫn và nhịp cắt

Viết lời đủ tự nhiên khi đọc liền mạch. Chọn giọng theo đối tượng và ngôn ngữ. Ưu tiên bản đọc đã có. Với bản dựng tự sản xuất, có thể dùng TTS cục bộ sẵn dùng như Piper, theo đúng ngôn ngữ và điều kiện sử dụng của model. Kiểm môi trường và model thực tế trước khi ghi âm. Dùng nhà cung cấp trực tuyến theo lựa chọn và quyền của người dùng. Nếu dùng TTS, giữ ổn định giọng giữa chương, kiểm cách đọc tên riêng và con số, và lưu bản gốc giọng riêng khỏi nhạc và hiệu ứng. Căn cảnh từ file đọc đã ráp. Dùng mốc từ hoặc câu tùy mức độ cần đồng bộ. Cho cơ chế lên hình ở từ khóa giải thích, chẳng hạn dừng nền đất đúng lúc nghe “stop” và giữ luồng khí chạy khi lời chuyển sang “air”.

Bản v2 có khoảng nghỉ qua điểm cắt khoảng 0,25–0,27 giây, khoảng nghỉ trong thoại dài nhất khoảng 0,40 giây và đuôi 0,46 giây, đo ở ngưỡng −42 dB. Đây là mẫu nhịp nhanh cho một đoạn 30 giây. Tập dài có thể dùng khoảng thở khác theo ý nghĩa. Khi có khoảng lặng kéo dài, hỏi nó đang phục vụ hình, thời gian đọc hay chủ ý kể. Gắn khoảng nghỉ có chủ ý vào beat map. Nếu người xem chỉ đang chờ câu tiếp theo, nối hoặc thu lại lời, dịch cut theo thoại, hoặc co phần hold. Giữ nhịp phát âm tự nhiên và âm cuối. Âm nhạc và hiệu ứng có thể hỗ trợ một khoảng thở đã có chủ đích. Khi chỉnh một demo có sẵn, đo lại toàn track sau khi sửa để phát hiện khoảng trống bị dồn sang chỗ khác. Nếu thời lượng và điểm cắt đều đã khóa mà việc rút khoảng nghỉ vẫn đòi thay nội dung hoặc thay hình, trình bày phạm vi cần đổi và hỏi người dùng trước.

Chạy helper từ bất kỳ thư mục nào. Truyền đường dẫn tới file giọng riêng và các điểm cắt cần đối chiếu. Dùng thời điểm tính từ đầu file giọng. Nếu file được đặt lệch trên timeline, trừ offset khi truyền điểm cắt và cộng lại khi đọc kết quả.

```text
python "<skill-folder>/scripts/check_voice_gaps.py" "assets/narration.wav" --cut 4.233 --cut 9.633 --cut 14.333
```

Tool cần FFmpeg và FFprobe trong PATH. Nó in JSON gồm các đoạn tín hiệu dưới ngưỡng, điểm cắt trong từng đoạn, khoảng nghỉ nội bộ dài nhất và những vùng nên rà. Mặc định đánh dấu vùng dài hơn 0,70 giây để xem xét. Có thể đổi `--noise-db`, `--min-gap` và `--review-above` theo file. Đọc số liệu cùng waveform và ngữ cảnh kể. Khi có khả năng nghe, nghe các mối nối, câu đọc số, từ riêng và đoạn pha nhiều lớp. Ghi rõ phạm vi kiểm âm đã thực hiện.

## Beat map để dựng

Mỗi hàng có thể gồm `mốc đầu–cuối | cụm thoại | ý khoa học | chủ thể | việc thay đổi trên hình | âm thanh | nối sang cảnh sau`. Đặt mốc theo bản đọc và chỉnh từng câu trước khi chia shot dài. Shot có thể đổi cự ly, chuyển lớp, hoặc thêm bước quan sát trong cùng một cảnh chính. Dùng thử cắt giữa hai hình có dấu hiệu chung để tránh khởi động lại ánh nhìn ở mỗi cut.

Ví dụ, khi nói rằng bề mặt rắn dừng nhưng khí tiếp tục dịch chuyển, cho một đường tham chiếu và nền dừng trên cùng mặt phẳng. Sau đó theo luồng khí hoặc nước tách khỏi tham chiếu. Caption chỉ dùng thuật ngữ và đại lượng cần đọc. Giữ phụ đề độc lập trong SRT để subtitle của nền tảng có thể bật tắt.

## Kiểm tra và xuất

- Dựng trên quy ước composition của launcher hiện hành. Gắn clip và timeline seek được, cố định seed khi cần mô phỏng và kiểm media trên đường render. Tách voice, score, ambience và SFX theo nhu cầu của tập. Đồng bộ nhạc và SFX ở các chuyển biến có ý nghĩa, giữ lời dễ nghe.
- Kiểm 2–4 khung quanh một chuyển động ở mỗi hero shot. Đọc contact sheet và mở các frame có chữ hay số ở kích thước nhỏ. Với cảnh mô phỏng, xem thứ tự tiến triển, trục, hướng, quan hệ tương đối, nhãn, và trạng thái vừa trước/vừa sau cut. Với tập dài, rải snapshot qua mọi chương và lấy thêm mẫu ở seam, chữ dày, biểu đồ và phần thuyết minh đầu tiên.
- Sửa lỗi linter/runtime và lỗi cản hiểu. Đo lại track thoại ở bản cuối. Gate kỹ thuật cần có mẫu browser thật. Gate hình cần xem frame. Nếu có đánh giá độc lập, đưa storyboard và ảnh mẫu để rà điểm mù.
- Sau render, dùng FFprobe xác minh thời lượng, codec, thông số hình và audio. Mở frame giải mã ở đầu, cuối, điểm cắt và chuyển động chính. Đo integrated loudness và true peak trên bản xuất. Mức xấp xỉ −16 đến −14 LUFS và true peak dưới −1 dBTP là điểm khởi đầu cho mix demo, có thể điều chỉnh theo nội dung và spec giao tệp.
- Giao MP4, bản dựng chỉnh được hoặc preview địa phương đã kiểm, và các tài liệu theo phạm vi. Ghi lỗi còn lại và phần xác minh thực tế. Chuyển sang [bàn giao YouTube](youtube-delivery.md) khi đầu ra dùng để đăng.

