# Koku-san (`刻さん`) — CH03 Documentary Character Library (v1.0)

Thư viện nhân vật đại diện cho kênh **CH03 Tài liệu & Lịch sử (`歴史の交差点`)**, thiết kế theo phong cách **Two-Tier 3D Matte Clay Historian** (lấy cảm hứng từ SAMS Terra mascot, dựng hoàn toàn bằng HTML5 Canvas deterministic để dẫn chuyện linh hoạt cùng tư liệu thật và B-roll).

## Đặc điểm tạo hình
- **Đầu & Tay/Chân:** Đất sét lì màu giấy cổ ngà ấm `#EAE0CA` (`#FBF5E8` highlight), dáng đầu nghiêng đặc trưng kết hợp ghim đỉnh đầu vàng đồng `#D4AF6A`.
- **Thân áo:** Đất sét lì xanh đá phiến `#253240` kèm viền sáng đồng `#D4AF6A` (tách nền rõ trên sân khấu tối `#0C0F14`) và ấn triện sáp son **`刻`** (`#D13B2E`).
- **Tỷ lệ lên hình:** Giữ vai trò Người dẫn chuyện / Sử gia tại bàn Sa bàn & Evidence Zoom (~35–45% cảnh dẫn), nhường 55–65% còn lại cho ảnh tư liệu thật, B-roll 1080p và 2.5D Cutout danh nhân thật.

## Cách dùng trong HyperFrames
```html
<script src="assets/characters/koku-buddy/rig.js"></script>
<script src="assets/characters/koku-buddy/presets.js"></script>
```
```js
KokuBuddy.play(ctx, t, { x: 1480, y: 760, action: "lantern_inspect", scale: 1.4 });
```
