# Yohaku-kun (`余白くん`) — CH02 Finance Character Library (v1.0)

Thư viện nhân vật đại diện cho kênh **CH02 Tài chính (`数字の余白`)**, thiết kế theo phong cách **3D Matte Clay Creature** (lấy cảm hứng từ SAMS mascot, dựng hoàn toàn bằng HTML5 Canvas deterministic để diễn hoạt từng micro-beat `0.5s–2.5s`).

## Đặc điểm tạo hình
- **Khối thân:** Đất sét lì (*Matte Clay*) màu vàng nghệ `#E5A00D` (`#FAD06C` highlight / `#B57306` shade), không viền đen cứng.
- **Đỉnh đầu:** Đôi tai mầm đồng xu / lá ngân hạnh (`複利` tăng trưởng kép).
- **Bụng & Ấn triện:** Mảng bụng giấy kem `#F5EFE2` kèm con dấu đỏ **`余`** (`#C82333`) đồng bộ với avatar `数字の余白`.
- **Song cực nền:** Tự động nổi bật trên cả nền giấy báo kem `#F4EFE4` lẫn nền tối khủng hoảng `#181614` (`darkStage: true`).

## Cách dùng trong HyperFrames
```html
<script src="assets/characters/yohaku-buddy/rig.js"></script>
<script src="assets/characters/yohaku-buddy/presets.js"></script>
```
```js
YohakuBuddy.play(ctx, t, { x: 1460, y: 760, action: "inspect_report", scale: 1.4 });
```
