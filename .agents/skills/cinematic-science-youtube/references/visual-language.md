# Ngôn ngữ hình ảnh

Cinematic Illustrated Science trộn ảnh có nguồn, minh họa, mô phỏng và chiều sâu 2.5D. Một scene có một điểm nhìn chủ đạo. Vật thể có thể quay lại khi lần sau cho thấy một trạng thái, tầng hoặc quan hệ khác. Khi cụm thoại đổi cơ chế, thử đổi cự ly, hệ quy chiếu hoặc biểu diễn trước khi chỉ tăng zoom hay thêm hiệu ứng.

## Chất liệu và hệ màu

Bản v2 dùng nền mực `#0A111D`, chữ kem `#FFF0D5`, hổ phách `#FFC777` cho mốc và số chính, cyan `#8FE2DF` cho luồng chuyển động, cùng Space Grotesk. Chọn màu bổ sung cho hiện tượng khác theo vai trò và giữ vai trò màu xuyên chương. Dùng foreground, midground và background khi chiều sâu giúp xác định cự ly hoặc quan hệ. Hạt nền, ánh sáng và parallax ở mức hỗ trợ nội dung. Kiểm độ tương phản, dấu, số và đơn vị ở kích thước điện thoại.

Brief phân bổ tham khảo 35% minh họa khoa học, 25% mô phỏng, 20% cinematic 2.5D/3D, 10% ẩn dụ và 10% dữ liệu/chữ. Dùng tỷ lệ này như gợi ý khi rà mức đa dạng của tập. Chất liệu có thể dùng lại giữa các tập gồm font, texture, lưới, camera rig, shape logic, nhãn, hệ màu và cách diễn tả vector. Chọn asset theo nội dung và giấy phép của từng tập. Khi cùng một cách dựng xuất hiện ở nhiều cảnh, tách phần lặp thành composition hoặc hàm có tham số. Để dữ liệu và nhãn riêng của từng tập ở nơi có thể kiểm lại cùng nguồn.

| Chất liệu | Quyết định sử dụng |
| --- | --- |
| SVG, HTML/CSS, GSAP | Sơ đồ, số liệu, mask, nhãn, chuyển động chính xác và composition chỉnh sửa được. |
| Canvas | Nhiều particle, luồng vật chất, mô phỏng có seed và biến đổi tính theo thời gian seek. |
| Three.js hoặc render 3D có kiểm | Hình học, vật thể hoặc chuyển động camera cần chiều sâu thật. |
| Ảnh tư liệu, lớp PNG hoặc minh họa nguyên bản | Hình dạng phức tạp, texture, hero shot và cắt lớp 2.5D. |
| B-roll, video sinh hoặc shader | Chuyển động hữu cơ, ánh sáng hoặc chất liệu có vai trò rõ trong cảnh. Ghi đúng nguồn và loại asset. |

Dùng bản sắc và hình ảnh có quyền sử dụng. Với minh họa tái dựng và ảnh sinh, mô tả đúng loại khi người xem có thể hiểu nó là tư liệu hoặc quan sát thật. Với mô phỏng minh họa, nói rõ nếu kích thước, quỹ đạo, màu, số particle hoặc thời gian đã được phóng đại để đọc.

## Mười hai loại cảnh

| Loại cảnh | Khi dùng | Chuyển động mang thông tin |
| --- | --- | --- |
| Chuyển tỷ lệ | Đi từ không gian lớn đến một cấu trúc nhỏ | Giữ điểm neo khi camera đi qua các tầng. Hiện mốc tỷ lệ nếu so sánh thực. |
| Cắt lớp | Dòng chảy, cấu trúc hoặc quá trình bên trong | Mở mặt cắt rồi chỉ rõ lớp nào thay đổi và lớp nào giữ làm tham chiếu. |
| So sánh kích thước | So sánh đại lượng, khoảng cách hoặc tốc độ | Cùng gốc, đơn vị và tỉ lệ. Biến đổi chiều dài theo số đo. |
| Mô phỏng hạt | Dòng chuyển động hoặc tương tác phân tán | Đổi hướng, mật độ hoặc tốc độ theo quy tắc mô hình. |
| Timeline tiến hóa | Trình tự và khoảng thời gian | Di chuyển qua mốc có tính tỉ lệ hoặc ghi rõ bước nhảy thời gian. |
| Nguyên nhân và hệ quả | Một thay đổi kích hoạt chuỗi sự kiện | Cho thấy điều kiện ban đầu, sự thay đổi, rồi chuyển động hoặc hệ quả còn lại. |
| Kịch bản song song | Hai kết quả theo hai giả định | Khởi tạo cùng trạng thái, đổi một biến, giữ chung thước đo. |
| Ẩn dụ thị giác | Khái niệm trừu tượng | Làm cho quan hệ thay đổi trên hình và đặt ranh giới của ẩn dụ khi cần. |
| Thế giới vi mô | Cấu trúc hoặc chuyển động nhỏ khó quan sát | Zoom qua lớp, dựng độ sâu, rồi theo một dấu hiệu có thể nhận biết. |
| Tách lớp vật thể | Các bộ phận và chức năng | Tách theo trục và giữ đường liên kết để người xem thấy thứ tự hoặc cấu trúc. |
| Biến đổi trạng thái | Trước và sau một ngưỡng | Giữ một tham chiếu, thay đổi các thuộc tính mà cơ chế thực sự tác động. |
| Hero shot điện ảnh | Mở câu hỏi, reveal hoặc payoff | Dùng ánh sáng, camera và bố cục để nhấn vào đối tượng hoặc kết luận vừa được giải thích. |

Ưu tiên chuyển cảnh có liên hệ vật lý. Ví dụ vạch cong chuyển thành đường trên bản đồ, nước rời một lớp cắt để dẫn vào góc nhìn dưới mặt nước, hoặc vòng tích luỹ quãng đường duỗi thành thanh so sánh. Chuyển động có thể vừa đủ khi người xem cần đọc. Trong một hold, thời gian phải đủ cho thông tin hoặc cảm xúc đang được truyền tải.

[Đối chiếu với mẫu đã duyệt](approved-demo-v2.md).

