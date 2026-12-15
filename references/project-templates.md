# Unified Progressive Project Templates (1 to 200+ Chapters)

Use ONE unified folder layout from Chương 1 so a short arc scales smoothly to a 200+ chapter epic with zero file migration.

```text
<project_dir>/
├── novel.config.json          # Hồ sơ độ dài mặc định (dai-chuong / standard / sieu-dai)
├── continuity.md              # Trạng thái hiện tại + tóm tắt arc đã đóng + phục bút đang mở
├── bible/
│   ├── world-rules.md         # Cảnh giới, quy tắc cứng, tiền tệ, từ điển thuật ngữ
│   ├── mc-sheet.md            # Sổ trạng thái nhân vật chính (cập nhật liên tục)
│   └── characters.md          # Chia 3 nhóm: Đang hoạt động / Tạm vắng mặt / Đã chết
├── arcs/
│   └── arc-01.md              # Dàn ý chi tiết 10-15 chương của Arc hiện tại
├── chapters/
│   └── chuong-001.md
├── master-outline.md          # (Chỉ thêm khi truyện > 30 chương: lộ trình 4-5 Quyển)
└── continuity-archive.md      # (Chỉ thêm khi đóng Arc: lưu chi tiết cũ & phục bút Đã thu hoạch)
```

---

## 1. `novel.config.json`

Đặt ở thư mục gốc dự án. Cả `build_context.py`, `check_chapter.py`, `check_project.py` và `export_book.py` đều tự đọc tệp này.

```json
{
  "title": "Tên truyện",
  "author": "Bút danh",
  "profile": "dai-chuong"
}
```

Các hồ sơ có sẵn:
- `"dai-chuong"` *(mặc định)*: 3.500-5.000 chữ (biên cứng 3.200-5.500), 4-5 cảnh, viết 2 lượt.
- `"standard"`: 2.000-3.000 chữ (biên cứng 1.900-3.200), 2-3 cảnh, viết 1 lượt.
- `"sieu-dai"`: 5.000-6.500 chữ (biên cứng 4.600-7.200), 5-6 cảnh, viết 2 lượt.

Có thể ghi đè riêng từng thông số trong JSON nếu cần (`target_min`, `target_max`, `hard_floor`, `hard_ceiling`).

---

## 2. `bible/world-rules.md`

```markdown
# World Rules: [Tên truyện]

- **Thể loại & Tông giọng:** [Tiên hiệp / Cổ đại / Quyền mưu / Đô thị tu tiên / Ngôn tình / Vô hạn lưu; giọng văn hoặc ghi chú từ đoạn mẫu người dùng]
- **Ngôi kể & Quy tắc POV:** [Ngôi 3 hạn tri theo nhân vật chính / Đa POV (chỉ đổi POV tại `* * *`, không nhảy đầu giữa cảnh)]
- **Xung đột lõi (Core Conflict):** [1-2 câu về mục tiêu và cái giá nhân vật chính phải trả]
- **Hệ thống cảnh giới / Thứ bậc:** [Liệt kê tuyến tính rõ ranh giới sức mạnh]
- **Quy tắc cứng & Cái giá (Hard Limits):** [Điều sức mạnh KHÔNG thể làm; cái giá để chống power creep]
- **Đơn vị tiền tệ, đo lường & Thời gian:** [Tỷ giá cố định, canh giờ, lịch pháp]

## Từ điển thuật ngữ
> Các thuật ngữ nhiều từ dưới đây được `check_project.py` tự động quét lỗi lệch chính tả/chữ hoa trên toàn truyện.
- **Thanh Vân Tông**: Tông môn chính phái khu Đông (không viết nhầm thành Thanh Văn Tông)
- **Tụ Khí Đan**: Đan dược luyện khí tầng 1-4
```

---

## 3. `bible/mc-sheet.md`

Cập nhật ngay sau mỗi chương có thay đổi cảnh giới, vật phẩm hoặc thương tích.

```markdown
# MC Sheet: [Tên nhân vật chính] (Cập nhật sau Chương N)

- **Cảnh giới / Địa vị hiện tại:** ...
- **Tình trạng cơ thể / Thương tích / Độc tố / Khế ước:** ...
- **Công pháp & Kỹ năng đang nắm:**
  - [Tên công pháp] (Tầng/Mức độ) | *Cái giá/Hạn chế:* ...
- **Hành trang & Tài nguyên hiện có:**
  - Tiền bạc / Linh thạch: [Số lượng chính xác]
  - Pháp bảo / Đan dược / Chứng cứ: [Liệt kê từng món, xóa ngay khi đã dùng hoặc mất]
- **Bí mật đang giữ & Phe phái đang nhắm vào:** ...
```

---

## 4. `bible/characters.md`

> **Quy tắc đặt tên:** Tránh tên AI/truyện mạng quá mòn (`Lâm Phong`, `Diệp Thần`, `Tiêu Viêm`, `Sở Mặc`, `Tô Mộc`, `Cố Hàn Thâm`, `Thẩm Thanh Thu`...) trừ khi người dùng chủ động yêu cầu.
> **Nạp có chọn lọc:** `build_context.py` chỉ trích mục `## Đang hoạt động`. Khi nhân vật chết, chuyển xuống `## Đã chết` và gắn `[Đã chết] (Chết tại Ch. N)` để `check_project.py` tự cảnh báo nếu nhân vật xuất hiện lại ở bất kỳ chương nào sau chương N.

```markdown
# Characters Registry: [Tên truyện]

## Đang hoạt động trong Arc hiện tại
### [Tên nhân vật]
- **Vai trò & Cảnh giới/Địa vị:** ...
- **Động cơ ngầm & Điểm yếu:** ...
- **Khẩu khí & Thói quen hành xử:** [Hành vi cụ thể, tránh tính từ chung chung]
- **Xưng hô với nhân vật chính:** [Xưng] - [Gọi] (điều kiện thay đổi: ...)

## Tạm vắng mặt
- **[Tên nhân vật]** (Lần cuối: Ch. N): [1 dòng vị trí & mối quan hệ]

## Đã chết / Đã loại khỏi mạch
- **[Tên nhân vật] [Đã chết]** (Chết tại Ch. N): [Nguyên nhân & hệ lụy còn lại]
```

---

## 5. `continuity.md`

```markdown
# Continuity Ledger: [Tên truyện]

## Tóm tắt các Arc đã khép (5-8 dòng/Arc; chi tiết chuyển sang `continuity-archive.md`)
- **Arc 01 (Ch. 1-12):** [Kết cục chính, hệ quả còn kéo dài]

## Trạng thái hiện tại (Cập nhật sau Chương N)
- **Thời gian trong truyện:** [Ngày/giờ/mùa, thời gian đã trôi qua]
- **Địa điểm hiện tại:** ...
- **Tình trạng cơ thể & Thương tích:** ...
- **Hành trang & Tài nguyên biến động:** ...
- **Quan hệ & Xưng hô vừa đổi:** [Ai biết bí mật gì, ai nợ ai, xưng hô nào vừa đổi]
- **Nhân quả trực tiếp cho đầu chương sau:** ...

## Bảng theo dõi phục bút đang mở (Foreshadowing Tracker)
> `build_context.py` tự bơm các dòng `Đang mở` thuộc Arc hiện tại hoặc quá 20 chương vào đầu gói ngữ cảnh; `check_project.py` cảnh báo mọi dòng quá 30 chương.

| ID | Chương gieo | Chi tiết phục bút | Thuộc Arc | Trạng thái | Ghi chú thu hoạch |
| --- | --- | --- | --- | --- | --- |
| PB-01 | Chương 001 | [Chi tiết cụ thể đã xuất hiện] | Arc 1 | Đang mở | [Dự kiến thu hoạch hoặc chuyển giao] |
```

---

## 6. `arcs/arc-NN.md` (Mẫu dàn ý Đại Chương 4-5 cảnh)

Chỉ viết chi tiết cho **Arc hiện tại** (10-15 chương). Khép Arc và chạy `check_project.py` rồi mới bung `arc-(NN+1).md`.

```markdown
# Arc 01: [Tên Arc] (Thuộc Quyển 1 | Dự kiến Ch. 1 - Ch. 12)

- **Mục tiêu Arc:** ...
- **Phản diện / Lực cản chính:** ...
- **Cái giá / Tổn thất bắt buộc:** ...
- **Phục bút cần gieo:** [PB-01, PB-02]
- **Phục bút cũ cần chạm / thu hoạch:** [Nếu có]
- **Phân bổ nhịp độ:** Xen kẽ *Chiến đấu / Đấu trí / Tài nguyên / Quan hệ*; không lặp 4 chương cùng áp lực hoặc 3 chương cùng kiểu kết.

## Danh sách chương
- **Chương 001 - [Tên chương]** (Loại áp lực: Đấu trí)
  - *Lưu ý mở đầu (riêng Ch. 1):* Vào thẳng áp lực/nguy cơ trong 500 chữ đầu, không giảng lịch sử thế giới.
  - Cảnh 1 (~950 chữ | POV: [Tên]): [Tình huống mở muộn] -> **Nhưng** [trở ngại tức thì] -> [micro-turn 1]
  - Cảnh 2 (~1.000 chữ | POV: [Tên]): [Thử phương án 1 & va chạm đối thoại] -> **Cho nên** [lộ sơ hở hoặc nâng cược]
  - *(Hết Lượt 1 ~2.000 chữ; ngắt `* * *` sang Lượt 2)*
  - Cảnh 3 (~950 chữ | POV: [Tên]): [Phản đòn / thương lượng / đột nhập] -> **Nhưng** [biến số bất ngờ]
  - Cảnh 4 (~1.100 chữ | POV: [Tên]): [Đỉnh điểm & trả giá thật] -> **Cho nên** [chốt đổi cục diện]
  - **State Shift:** [Vật phẩm / Quan hệ / Bí mật / Tổn thất cụ thể]
  - **Kiểu kết chương:** Hành động bất khả nghịch (chọn 1 trong 4: Hành động bất khả nghịch / Lộ thông tin / Biến cố nhân quả / Lời thoại ép thế)
```

---

## 7. `master-outline.md` (Chỉ thêm khi truyện > 30 chương)

```markdown
# Master Outline: [Tên truyện] (Dự kiến ~200 chương)

## Trục lõi toàn truyện
- **Câu hỏi trung tâm:** [Điều chỉ được giải đáp hoàn toàn ở Quyển cuối]
- **Kết cục định hướng:** [Trạng thái cuối cùng của nhân vật chính & thế giới]
- **Quy tắc leo thang giữa các Quyển:** Mỗi Quyển đổi bản đồ/tầng thế lực và nâng cấp loại cái giá phải trả.

## Quyển 1: [Tên Quyển] (Ch. 1 - Ch. 45)
- **Sân chơi / Thế lực chính:** ...
- **Mốc đột phá của nhân vật chính:** ...
- **Biến cố khép Quyển:** ...
- **Các Arc dự kiến:** Arc 01 (Ch. 1-12), Arc 02 (Ch. 13-28), Arc 03 (Ch. 29-45)
```

---

## 8. `chapters/chuong-NNN.md` & Chat Fallback Block

```markdown
# Chương NNN: [Tên chương]

[Nội dung chương sạch theo hồ sơ độ dài đang chọn. Dùng dấu `* * *` đứng riêng một dòng khi chuyển cảnh hoặc đổi POV. Không ghi tiêu đề cảnh phụ trừ khi người dùng yêu cầu.]
```

Chỉ dùng khối dưới đây khi viết dài kỳ trong khung chat (không có workspace):

```markdown
---
**Trạng thái cuối chương (Chương N):**
- **Thời gian & Địa điểm:** ...
- **Thương tích & Tài nguyên:** ...
- **Biến đổi vừa xảy ra:** ...
- **Phục bút đang mở:** ...
```
