# chinese-novel-writer

Skill siêu gọn (**6 tệp runtime**, tự đứng độc lập 100%) để viết tiểu thuyết phong cách Trung Quốc (*tiên hiệp, huyền huyễn, cổ đại, cung đấu, quyền mưu, đô thị tu tiên, ngôn tình, vô hạn lưu*) bằng tiếng Việt mượt theo từng chương, tối ưu đặc biệt cho **Gemini Web (Nhiệm vụ / Kỹ năng)** và các coding agent cục bộ.

## Điểm cốt lõi

- **Siêu nhẹ cho Gemini Web:** Toàn bộ gói chỉ gồm **6 tệp** (dư 4/10 slot tải tệp riêng của Gemini Web), `SKILL.md` dưới 900 chữ, đầu ra script tự nén còn 1 dòng khi `PASS`.
- **Lưu ngữ cảnh gọn, không lặp khi viết tiếp:** `build_context.py --save-snapshot` nén trạng thái vào `context-snapshot.md` (trần cứng <=700 chữ). Khi viết tiếp trong **cùng luồng** dùng `--mode delta` (~250-400 chữ, chỉ lấy beat mới + biến động mới, không lặp nền cũ); khi mở **luồng mới / chạy định kỳ** dùng `--mode resume` (trần cứng <=1.100 chữ). Chat không VM hỗ trợ thẻ **Save Card (~200 chữ)**.
- **Đại Chương mặc định (3.500-5.000 chữ/chương) không thủy chữ:** Viết 2 lượt theo 4-5 cảnh nhân quả (`dai-chuong` mặc định; hỗ trợ `standard` 2.000-3.000 và `sieu-dai` 5.000-6.500 qua `novel.config.json`).
- **Kiểm toán chuẩn hóa mật độ & nhịp văn:** `check_chapter.py` chuẩn hóa lỗi theo 1.000 chữ, đo tỷ lệ đối thoại (`15%-72%`), cân bằng cảnh `* * *`, đơn điệu nhịp câu (6+ câu liền sàn sàn nhau), độ dài đoạn di động và diệt văn convert/kết chương sáo rỗng.
- **Kiểm toán trường thiên nhanh O(N):** `check_project.py` quét lệch thuật ngữ bằng regex biên dịch 1 lần (`--recent 10` mặc định, `--all` khi chốt Quyển), quét nhân vật `[Đã chết]` trên mọi chương sau chương chết, phục bút treo >30 chương và lặp >=3 kiểu kết chương / >=4 loại áp lực.
- **Đóng gói đọc/nghe tức thì:** `export_book.py` xuất **EPUB 3** (có mục lục), **TXT sạch** hoặc **TTS-ready TXT** bằng Python stdlib thuần.

## Cấu trúc thư mục

```text
chinese-novel-writer-skill/
├── SKILL.md                             # Hợp đồng chương <900 chữ, độc lập 100%
├── references/
│   └── craft-and-templates.md           # Mẫu dự án 1->200+ chương, xưng hô, diệt convert, 10 luật Humanizer
├── scripts/
│   ├── build_context.py                 # Lưu context-snapshot.md (<=700w) + gói delta / resume (<=1.100w)
│   ├── check_chapter.py                 # Hồ sơ độ dài + kiểm mật độ/1k chữ, thoại, nhịp câu, cảnh * * *
│   ├── check_project.py                 # Quét thuật ngữ regex nhanh, [Đã chết], phục bút, lặp kết
│   └── export_book.py                   # Xuất EPUB 3 / TXT sạch / TTS-ready TXT
├── tools/
│   └── package_gemini_zip.py            # Đóng gói đúng 6 tệp runtime chuẩn LF cho Gemini Web
└── tests/                               # Bộ unit test Python & nhật ký kiểm thử TDD
```

## Cài đặt nhanh

### 1. Trên Gemini Web (Nhiệm vụ / Kỹ năng)
- **Cách 1:** Tải `chinese-novel-writer-gemini.zip` tại trang **Releases** rồi upload trực tiếp vào mục **Kỹ năng (Skills)** của Gemini Web.
- **Cách 2:** Tự đóng gói từ mã nguồn:
  ```bash
  python tools/package_gemini_zip.py
  # Xuất ra: dist/chinese-novel-writer-gemini.zip (6 tệp ở gốc, chuẩn LF)
  ```

### 2. Trên Coding Agent cục bộ (Antigravity / Gemini CLI / Codex)
Sao chép `SKILL.md`, `references/` và `scripts/` vào `~/.gemini/config/skills/chinese-novel-writer/` hoặc `~/.agents/skills/chinese-novel-writer/`.

## Lệnh nhanh (Python 3.12+ stdlib thuần)

```bash
# Lưu ngữ cảnh gọn sau khi xong chương
python3 scripts/build_context.py <project_dir> --save-snapshot

# Nạp ngữ cảnh khi viết tiếp (cùng luồng dùng delta; luồng mới/định kỳ dùng resume)
python3 scripts/build_context.py <project_dir> --mode delta
python3 scripts/build_context.py <project_dir> --mode resume

# Kiểm tra chương (mặc định dai-chuong 3.500-5.000 chữ; 1 dòng khi PASS)
python3 scripts/check_chapter.py <project_dir>/chapters/chuong-001.md

# Kiểm toán dự án (mặc định quét thuật ngữ 10 chương gần nhất; --all cho toàn bộ)
python3 scripts/check_project.py <project_dir>
python3 scripts/check_project.py <project_dir> --all

# Xuất sách đọc/nghe
python3 scripts/export_book.py <project_dir> --format epub
python3 scripts/export_book.py <project_dir> --format tts --from 1 --to 20
```
