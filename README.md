# chinese-novel-writer

Skill viết tiểu thuyết phong cách Trung Quốc (*tiên hiệp, huyền huyễn, cổ đại, cung đấu, quyền mưu, đô thị tu tiên, ngôn tình, vô hạn lưu*) bằng tiếng Việt mượt theo từng chương, hỗ trợ từ hồi ngắn đến trường thiên 200+ chương. Chạy độc lập 100% (không phụ thuộc skill ngoài), tương thích cả **Gemini Web (Nhiệm vụ / Kỹ năng)** lẫn các agent cục bộ.

## Điểm cốt lõi

- **Hỗ trợ Đại Chương mặc định (3.500-5.000 chữ/chương) không "thủy chữ":** Quy trình viết 2 lượt theo từng cảnh (4-5 cảnh/chương, mỗi cảnh ~850-1.100 chữ có xung đột và bước ngoặt nhỏ), cấu hình linh hoạt qua `novel.config.json` (`dai-chuong`, `standard` 2.000-3.000, `sieu-dai` 5.000-6.500).
- **Tránh kết thúc vô nghĩa (2 tầng):** Kết chương xoay vòng 4 dạng đổi cục diện cụ thể (hành động bất khả nghịch, lộ thông tin, biến cố nhân quả, lời thoại ép thế); kết hồi/truyện đối chiếu bảng phục bút để tránh *lạn vĩ*.
- **Kiểm toán cơ học & chống thủy chữ:** `check_chapter.py` đo chính xác số chữ, tỷ lệ đối thoại/tự sự, cân bằng số cảnh `* * *`, độ đa dạng nhịp câu, độ dài đoạn di động và lọc văn convert/sáo ngữ AI chuẩn hóa mật độ theo 1.000 chữ.
- **Quản lý trí nhớ 200+ chương tự động:** `build_context.py` gom đúng ngữ cảnh cần nạp (chỉ lấy nhân vật `Đang hoạt động` và bơm phục bút sắp hạn lên đầu); `check_project.py` kiểm tra thiếu chương, nhân vật `[Đã chết]`, lệch thuật ngữ và lặp kiểu kết chương.
- **Đóng gói đọc/nghe ngay:** `export_book.py` xuất trực tiếp sang `.epub` (EPUB 3 có mục lục), `.txt` sạch hoặc `.tts.txt` tối ưu cho app đọc truyện TTS tiếng Việt.
- **Tối ưu cho Gemini Web Nhiệm vụ (Tasks):** Tự đứng độc lập (tích hợp sẵn 10 quy tắc Vietnamese Humanizer), ưu tiên `python3` + chuẩn LF cho Cloud VM Linux, hỗ trợ cả tương tác lẫn chạy định kỳ (đúng 1 chương/lần + xuất file tải về).

## Cấu trúc thư mục

```text
chinese-novel-writer-skill/
├── SKILL.md                              # Hợp đồng chương, quy trình 7 bước & chế độ Gemini Tasks
├── references/
│   ├── project-templates.md              # Cấu trúc dự án tăng tiến 1 -> 200+ chương
│   └── prose-and-anti-patterns.md        # Xưng hô, diệt convert, giãn cảnh đại chương, humanizer
├── scripts/
│   ├── config_loader.py                  # Hồ sơ độ dài & đọc novel.config.json + UTF-8 đa nền tảng
│   ├── build_context.py                  # Biên dịch gói ngữ cảnh chọn lọc trước khi viết chương N
│   ├── check_chapter.py                  # Kiểm tra độ dài, convert-ese, sáo ngữ, nhịp & thủy chữ
│   ├── check_project.py                  # Kiểm toán canon, phục bút >30 ch, người chết, lặp kết
│   └── export_book.py                    # Xuất EPUB 3 / TXT sạch / TTS-ready TXT (stdlib thuần)
├── tools/
│   └── package_gemini_zip.py             # Đóng gói file .zip đúng 8 tệp runtime chuẩn LF cho Gemini Web
└── tests/
    ├── test_check_chapter.py             # Unit test cho config_loader & check_chapter
    ├── test_project_tools.py             # Unit test cho build_context, check_project, export_book & packager
    ├── scenarios.md                      # 3 kịch bản kiểm thử áp lực
    └── tdd-log.md                        # Nhật ký kiểm thử RED -> GREEN -> REFACTOR
```

## Cài đặt nhanh

### 1. Dùng trên Gemini Web (Nhiệm vụ / Kỹ năng)
Không tải nút *Download ZIP* mặc định của GitHub (vì có thư mục bọc ngoài và thừa file test vượt giới hạn 10 tệp). Thay vào đó:
- **Cách 1 (Nhanh nhất):** Tải file `chinese-novel-writer-gemini.zip` tại trang **Releases** của repo này rồi upload trực tiếp vào phần **Kỹ năng (Skills)** trên Gemini Web.
- **Cách 2 (Tự đóng gói từ mã nguồn):**
  ```bash
  python tools/package_gemini_zip.py
  # Xuất ra: dist/chinese-novel-writer-gemini.zip (đúng 8 tệp runtime, SKILL.md ở gốc, chuẩn LF)
  ```
- Sau khi tải lên, trong phần **Nhiệm vụ (Tasks)** bạn có thể gọi `@chinese-novel-writer` (hoặc nhắn trực tiếp) với các câu lệnh ngắn:
  - *"Khởi tạo truyện mới thể loại tiên hiệp..."*
  - *"Viết tiếp chương sau"* (hoặc đặt lịch định kỳ mỗi ngày viết 1 chương)
  - *"Kiểm toán dự án"* / *"Xuất EPUB từ chương 1 đến 10"*

### 2. Dùng trên Coding Agent cục bộ (Antigravity / Gemini CLI / Codex)
Sao chép các thành phần runtime (`SKILL.md`, `references/`, `scripts/`) vào thư mục skill của agent (ví dụ `~/.gemini/config/skills/chinese-novel-writer/` hoặc `~/.agents/skills/chinese-novel-writer/`).

## Công cụ dòng lệnh (Python 3.12+ stdlib thuần)

*(Dùng `python3` trên Linux/macOS/Gemini VM hoặc `python` trên Windows)*

```bash
# 1. Gom gói ngữ cảnh gọn trước khi viết chương tiếp theo
python3 scripts/build_context.py <project_dir>

# 2. Kiểm tra một chương (tự nhận novel.config.json hoặc mặc định dai-chuong 3.500-5.000 chữ)
python3 scripts/check_chapter.py <project_dir>/chapters/chuong-001.md
python3 scripts/check_chapter.py <project_dir>/chapters/chuong-001.md --profile standard --json

# 3. Kiểm toán toàn dự án (mỗi 10 chương hoặc cuối Arc)
python3 scripts/check_project.py <project_dir>

# 4. Xuất sách đọc thử hoặc file sạch nghe TTS
python3 scripts/export_book.py <project_dir> --format epub
python3 scripts/export_book.py <project_dir> --format tts --from 1 --to 20
```
