# Focus Buddy / Jun-Buddy Character Library (v2.0)

Thư viện nhân vật **Jun-Buddy (`ユングの眼鏡Jun` Editorial Edition)** dùng chung cho các video HyperFrames (hỗ trợ cả short-form và long-form nhiều chương).

## Nâng cấp ở v2.0
- **Cặp kính tròn gọng mảnh (`ユングの眼鏡`):** Tròng kính phản chiếu ánh sáng khi phân tích (`determined` / `deep_focus`), tự trượt nhẹ khi kiệt sức (`tired`) hoặc lệch khi lo âu (`anxious`). Có thể tắt bằng `glasses: false`.
- **Tay giấy tối giản (`handStyle: "paper"`):** Thay thế găng đấm bốc cam bằng bàn tay cắt giấy thanh lịch hợp tông tâm lý học người lớn (giữ fallback `handStyle: "terracotta"` nếu cần).
- **Preset mới:** `adjust_glasses` (đẩy kính phân tích tài liệu) và `contemplate` (suy ngẫm chiều sâu).

## Cấu trúc
- `rig.js`: Bộ vẽ lõi (`FocusRig.drawBuddy`, `FocusRig.drawBuddyTopDown`, `takeSquash`, `lerpArm`, `boil` 12fps).
- `presets.js`: Kho động tác & biểu cảm (`FocusBuddy.ACTIONS`, `FocusBuddy.play`).
- `manifest.json`: Danh mục mood/action cho Agent đọc nhanh.

## Cách dùng trong dự án mới
1. Copy thư mục `d:\html-video\characters\focus-buddy\` vào `outputs/<du-an>/assets/characters/focus-buddy/`.
2. Nhúng vào `<head>` của `index.html`:
   ```html
   <script src="assets/characters/focus-buddy/rig.js"></script>
   <script src="assets/characters/focus-buddy/presets.js"></script>
   ```
3. Gọi trong `render(t)`:
   ```js
   FocusBuddy.play(ctx, t, { x: 960, y: 760, action: "wave", scale: 1.5 });
   ```
4. Để thêm động tác mới, chỉ cần thêm hàm vào `ACTIONS` trong `presets.js`.
