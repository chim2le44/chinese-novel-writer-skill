# Craft Guide, Vietnamese Humanizer & Unified Templates

Single compact reference for `chinese-novel-writer`. Always prioritize a user-provided writing sample over any default rule below.

---

## 1. Unified Progressive Project Layout (1 to 200+ Chapters)

Start lean (Ch. 1-30) and add `master-outline.md` + `continuity-archive.md` past Ch. 30 with zero file migration:

```text
<project_dir>/
├── novel.config.json          # {"title":"...","author":"...","profile":"dai-chuong"}
├── context-snapshot.md        # Auto-generated <=700w compact state (--save-snapshot)
├── continuity.md              # Trạng thái hiện tại + tóm tắt Arc đã khép + bảng phục bút
├── bible/
│   ├── world-rules.md         # Cảnh giới, quy tắc cứng, tiền tệ, ## Từ điển thuật ngữ
│   ├── mc-sheet.md            # Sổ nhân vật chính (cảnh giới, thương tích, tài nguyên)
│   └── characters.md          # ## Đang hoạt động / ## Tạm vắng mặt / ## Đã chết
├── arcs/arc-01.md             # Dàn ý cuộn 10-15 chương (chỉ bung Arc hiện tại)
└── chapters/chuong-001.md     # Chương sạch; ngắt cảnh & chuyển POV bằng * * *
```

### Compact File Schemas

**`bible/world-rules.md`**
```markdown
# World Rules: [Tên truyện]
- **Thể loại & Tông giọng:** [Tiên hiệp / Cổ đại / Đô thị / Ngôn tình / Vô hạn lưu; giọng mẫu]
- **Ngôi kể & POV:** [Ngôi 3 hạn tri / Đa POV — chỉ đổi POV tại `* * *`]
- **Xung đột lõi & Cái giá (Hard Limits):** [Giới hạn sức mạnh chống power creep]
- **Cảnh giới / Tiền tệ / Thời gian:** [Tuyến tính, cố định]

## Từ điển thuật ngữ
- **Thanh Vân Tông**: Tông môn chính phái (check_project.py tự quét lệch dấu/chữ hoa)
```

**`bible/mc-sheet.md`**
```markdown
# MC Sheet: [Tên MC] (Sau Ch. N)
- **Cảnh giới / Địa vị:** ...
- **Thương tích / Độc tố / Khế ước:** ...
- **Công pháp / Kỹ năng & Cái giá:** ...
- **Tài nguyên / Pháp bảo / Chứng cứ:** [Xóa ngay khi đã dùng hoặc mất]
- **Bí mật đang giữ & Phe nhắm vào:** ...
```

**`bible/characters.md`** *(Tránh tên AI mòn: Lâm Phong, Diệp Thần, Tiêu Viêm, Sở Mặc, Tô Mộc, Cố Hàn Thâm, Thẩm Thanh Thu)*
```markdown
# Characters Registry
## Đang hoạt động trong Arc hiện tại
### [Tên nhân vật]
- **Vai trò & Cảnh giới:** ...
- **Động cơ ngầm & Thói quen:** [Cụ thể, không dùng tính từ sáo]
- **Xưng hô với MC:** [Xưng] - [Gọi] (điều kiện đổi: ...)

## Tạm vắng mặt
- **[Tên]** (Lần cuối: Ch. N): [1 dòng vị trí]

## Đã chết / Đã loại khỏi mạch
- **[Tên] [Đã chết]** (Chết tại Ch. N): [Nguyên nhân & hệ lụy]
```

**`continuity.md`**
```markdown
# Continuity Ledger
## Tóm tắt các Arc đã khép (5-8 dòng/Arc; chi tiết cũ đẩy sang continuity-archive.md)
- **Arc 01 (Ch. 1-12):** [Kết cục & hệ quả còn kéo dài]

## Trạng thái hiện tại (Sau Ch. N)
- **Thời gian & Địa điểm:** ...
- **Thương tích & Tài nguyên vừa đổi:** ...
- **Quan hệ / Xưng hô / Bí mật vừa lộ:** ...
- **Nhân quả xử lý ngay đầu chương sau:** ...

## Bảng theo dõi phục bút đang mở
| ID | Chương gieo | Chi tiết phục bút | Thuộc Arc | Trạng thái | Ghi chú thu hoạch |
| --- | --- | --- | --- | --- | --- |
| PB-01 | Chương 001 | [Chi tiết cụ thể] | Arc 1 | Đang mở | [Dự kiến trả] |
```

**`arcs/arc-NN.md`** *(Dàn ý Đại Chương 4-5 cảnh; luân phiên Loại áp lực & Kiểu kết chương)*
```markdown
# Arc 01: [Tên Arc] (Ch. 1-12)
- **Mục tiêu / Phản diện / Cái giá bắt buộc:** ...
- **Phục bút gieo / thu hoạch:** [PB-01...]

## Danh sách chương
- **Chương 001 - [Tên chương]** (Loại áp lực: Đấu trí)
  - Cảnh 1 (~950w | POV): [Vào muộn] -> **Nhưng** [vật cản] -> [micro-turn 1]
  - Cảnh 2 (~1.000w | POV): [Leo thang đối thoại] -> **Cho nên** [nâng cược]
  - *(Hết Lượt 1 -> `* * *` sang Lượt 2)*
  - Cảnh 3 (~950w | POV): [Phản đòn] -> **Nhưng** [biến số]
  - Cảnh 4 (~1.100w | POV): [Đỉnh điểm & trả giá] -> **Cho nên** [chốt cục diện]
  - **State Shift:** ...
  - **Kiểu kết chương:** Hành động bất khả nghịch
```

**Save Card (Chat Fallback không VM — dán sang luồng mới, <= 200 chữ)**
```markdown
---
**Save Card (Sau Chương N):**
- **Cốt lõi & Cảnh giới MC:** [1 dòng]
- **Thời điểm, Địa điểm & Thương tích:** [1 dòng]
- **Vật phẩm / Tài nguyên / Xưng hô vừa đổi:** [1 dòng]
- **Phục bút đang mở:** [PB-01: ...; PB-02: ...]
- **Móc nối đầu Ch. N+1:** [1 câu hậu quả trực tiếp]
```

---

## 2. Genre Register & Xưng hô Matrix

| Thể loại | Khẩu khí & Nhịp văn | Xưng hô chuẩn |
| --- | --- | --- |
| **Tiên hiệp / Huyền huyễn** | Gọn, sắc, động từ mạnh; Hán Việt đúng chỗ cho cảnh giới/tông môn, không cổ phong rườm rà. | Ta - ngươi, tại hạ - các hạ, vãn bối - tiền bối, bản tọa/lão phu - tiểu bối. |
| **Cổ đại / Cung đấu / Quyền mưu** | Kiềm chế, giàu ẩn ý, lễ nghi ẩn đe dọa. | Ta - ngươi, thần/nô tỳ - bệ hạ/nương nương, bổn cung/bổn vương, chàng - thiếp. |
| **Đô thị / Đô thị tu tiên** | Tiếng Việt hiện đại tự nhiên, thoại nhanh sắc; chỉ dùng Hán Việt khi đụng cổ võ/tu chân. | Tôi - anh/chị/cậu/ông, tao - mày, em - anh. |
| **Ngôn tình** | Giữ căng cảm xúc qua hành vi nhỏ và đối thoại lệch nhịp. | Đổi xưng hô là một **state shift** có lý do tâm lý rõ ràng. |
| **Vô hạn lưu / Sinh tồn** | Lạnh, cụ thể về quy tắc, không gian, đếm ngược; bỏ cảm thán thừa. | Tôi - cô/anh/cậu, mã số/biệt danh phó bản. |

---

## 3. Anti-Convert Rules (Diệt văn convert)

| CẤM (Văn convert) | Tiếng Việt tự nhiên |
| --- | --- |
| `bán thưởng` / `sau một lát công phu` | im lặng hồi lâu / chờ hai nhịp thở |
| `bất quá` / `nhưng mà là` | nhưng / chỉ là / song / có điều |
| `cư nhiên` / `dĩ nhiên là` | vậy mà / không ngờ lại / hóa ra |
| `hảo gia hỏa` / `cái gì quỷ` | được lắm / ra tay gắt thật / chuyện quái gì |
| `nhìn xem hắn/nàng` / `một bộ [X] bộ dáng` | nhìn hắn / vẻ mặt [X] / điệu bộ [X] |
| `lộ ra một tia [X]` / `vô luận` | thoáng [X] / bất kể / dù là |
| `như có điều suy nghĩ` / `tùy theo tiếng nói` | trầm ngâm / khẽ nheo mắt / lời vừa dứt |
| `trong lòng thầm nghĩ` / `nhịn không được mà` | viết thẳng ý nghĩ hoặc phản xạ cơ thể |
| `trực tiếp liền` / `lập tức liền` / `thời điểm` | lập tức / thẳng tay / lúc, khi |
| `đem [vật] đặt/cất` / `một cái tiếng/ánh mắt` | đặt/cất [vật] / một tiếng, một ánh nhìn |

---

## 4. Giãn cảnh Đại Chương (3.500-5.000 chữ không "thủy chữ")

- **Cấm tóm tắt thời gian:** Thay vì *"Hai người mặc cả nửa canh giờ rồi chốt giá"*, hãy diễn đủ 3 hiệp trả giá (ra đòn phủ đầu -> đối phương bóc điểm yếu -> đổi điều kiện bằng lá bài khác).
- **Cài vật cản vật lý giữa lời thoại:** Giữ tỷ lệ thoại **20%-55%** (trừ cảnh độc hành); xen hành động nhỏ lộ tâm lý thật (che vết máu, đẩy chén trà nguội, nghe tiếng bước chân ngoài hiên).
- **Mỗi cảnh bắt buộc có Micro-Turn:** Kết cảnh phải lệch thế so với lúc mở cảnh để đẩy nhân quả sang cảnh tiếp theo.
- *Ví dụ:* Đừng tóm tắt *"Lâm Trạch nhẫn nhịn đưa 2 lượng bạc đổi phiếu than"* (15 chữ) -> mở thẳng cảnh chấp sự đẩy bình thuốc nứt ra mép bàn, đấu số liệu sổ kho tháng trước, ép giá 5 điểm công huân, Lâm Trạch lật mảnh giấy kho có nét bút cháu ông ta để đổi phiếu đủ định mức, rồi chấp sự sai tay chân xuống kiểm hộc xỉ tối nay (~900 chữ căng liền mạch).

---

## 5. Built-in 10-Rule Vietnamese Humanizer Pass

Bảo vệ lời thoại đặc trưng, tên riêng, cảnh giới, số liệu tài nguyên, thương tích và giọng mẫu người dùng. Sau đó cắt sạch 10 dấu hiệu AI sau:

1. **Tương phản dàn dựng (`Không phải X, mà là Y` / `Không chỉ X, mà còn Y`):** Nói thẳng sự việc (chỉ giữ khi sửa hiểu lầm thật của nhân vật).
2. **Câu chốt đạo lý 1 dòng & chuỗi câu cụt làm màu:** Cắt *"bánh xe vận mệnh..."*, *"mọi thứ chỉ mới bắt đầu..."*.
3. **Dẫn nhập dàn dựng:** Cắt *"Điều đáng sợ nhất nằm ở chỗ..."*, *"Suy cho cùng..."*, *"Có người sẽ cho rằng..."*.
4. **Bộ ba ép buộc (Forced Triads):** Bỏ kiểu ghép 3 tính từ trùng nghĩa (*"lạnh lẽo, tàn nhẫn và đầy uy áp"*); thay bằng 1 hành động cụ thể.
5. **Lặp mở đoạn & nhịp câu phẳng:** Tránh 3 đoạn liên tiếp cùng mở bằng *"Hắn..."* và tránh 6+ câu tự sự liên tiếp dài sàn sàn nhau.
6. **Gạch ngang giữa câu (`—` / `–` / ` -- `):** Thay bằng dấu phẩy, chấm hoặc hai chấm (chỉ giữ `- ` mở thoại và khoảng số `20–30`).
7. **Sáo ngữ cơ thể truyện mạng:** Cấm lặp `hít một hơi thật sâu`, `ngụm khí lạnh`, `luồng điện chạy dọc sống lưng`, `đồng tử co rút`, `khóe môi nhếch lên`, `siết chặt nắm tay`, `tim đập lỡ một nhịp`, `ánh mắt sắc như dao`, `toàn thân run lên bần bật`, `mí mắt giật liên hồi`.
8. **Bình luận giải thích hộ người đọc:** Cắt *"như thể khẳng định vị thế..."*, *"đánh dấu bước ngoặt..."*.
9. **Xả giải thích (Exposition Dump) & đoạn dài di động:** Không giảng 150 chữ về lịch sử pháp bảo giữa trận đánh; giữ phần lớn đoạn tự sự dưới ~100 chữ, tách mọi đoạn >180 chữ.
10. **Rác hội thoại AI:** Xóa sạch câu chào, lời tự khen, emoji và log kỹ thuật khỏi bản chương cuối.

---

## 6. Mẫu sửa kết chương vô nghĩa -> 4 dạng đổi cục diện

- **CẤM:** *"Lâm Trạch nhìn đèn dầu, biết bánh xe vận mệnh đã xoay."* | *"Thu dọn xong, hắn tắt đèn đi ngủ."* | *"Ngoài cửa sổ có một bóng đen lướt qua, mỉm cười đầy ẩn ý."*
- **ĐẠT (xoay vòng 4 dạng):**
  1. *Hành động bất khả nghịch:* *"Nghe tiếng tuần đêm sát vách, Lâm Trạch rạch thẳng vào rãnh phù đáy lò, đổ ập bình Thanh Linh Dịch cuối cùng xuống khe nứt rồi gõ liền ba hồi Cảnh Hỏa Đồng Chung."*
  2. *Lộ thông tin / Lật bài:* *"Lật mảnh ngọc vừa nạy dưới ánh than tàn, Lâm Trạch khựng tay trước ba chữ nhỏ khắc ở mặt sau: Chu Bỉnh tặng."*
  3. *Biến cố nhân quả:* *"Hắn vừa lau vết máu trên ngón tay thì nắp Lò số bảy bật nảy lên một tấc, luồng hàn khí đóng băng cả vũng nước dưới chân kiềng ngay lúc tuần đinh đẩy cửa."*
  4. *Lời thoại ép thế:* *"Cửa gỗ chưa khép hết, giọng Trưởng lão vọng xuống trong sương đêm: 'Luồng hàn khí trong xương tay trái ngươi chính là ấn ký của kẻ giữ nửa mảnh đồng còn lại.'"*
