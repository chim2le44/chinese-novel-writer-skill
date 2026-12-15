# chinese-novel-writer

Skill viết tiểu thuyết phong cách Trung Quốc (*tiên hiệp, huyền huyễn, cổ đại, cung đấu, quyền mưu, đô thị tu tiên, ngôn tình, vô hạn lưu*) bằng tiếng Việt mượt theo từng chương, hỗ trợ từ hồi ngắn đến trường thiên 200+ chương.

## Điểm cốt lõi

- **Hỗ trợ Đại Chương mặc định (3.500-5.000 chữ/chương) không "thủy chữ":** Chuyển sang quy trình viết 2 lượt theo từng cảnh (4-5 cảnh/chương, mỗi cảnh ~850-1.100 chữ có xung đột và bước ngoặt nhỏ), cấu hình linh hoạt qua `novel.config.json` (`dai-chuong`, `standard` 2.000-3.000, `sieu-dai` 5.000-6.500).
- **Tránh kết thúc vô nghĩa (2 tầng):** Kết chương xoay vòng 4 dạng đổi cục diện cụ thể (hành động bất khả nghịch, lộ thông tin, biến cố nhân quả, lời thoại ép thế); kết hồi/truyện đối chiếu bảng phục bút để tránh *lạn vĩ*.
- **Kiểm toán cơ học & chống thủy chữ:** `check_chapter.py` đo chính xác số chữ, tỷ lệ đối thoại/tự sự, cân bằng số cảnh `* * *`, độ đa dạng nhịp câu, độ dài đoạn di động và lọc văn convert/sáo ngữ AI chuẩn hóa mật độ theo 1.000 chữ.
- **Quản lý trí nhớ 200+ chương tự động:** `build_context.py` gom đúng ngữ cảnh cần nạp (chỉ lấy nhân vật `Đang hoạt động` và bơm phục bút sắp hạn lên đầu); `check_project.py` kiểm tra thiếu chương, nhân vật `[Đã chết]`, lệch thuật ngữ và lặp kiểu kết chương.
- **Đóng gói đọc/nghe ngay:** `export_book.py` xuất trực tiếp sang `.epub` (EPUB 3 có mục lục), `.txt` sạch hoặc `.tts.txt` tối ưu cho app đọc truyện TTS tiếng Việt.

## Cấu trúc thư mục

```text
chinese-novel-writer-skill/
├── SKILL.md                              # Hợp đồng chương & quy trình 7 bước
├── references/
│   ├── project-templates.md              # Cấu trúc dự án tăng tiến 1 -> 200+ chương
│   └── prose-and-anti-patterns.md        # Xưng hô, diệt convert, giãn cảnh đại chương, humanizer
├── scripts/
│   ├── config_loader.py                  # Hồ sơ độ dài & đọc novel.config.json + UTF-8 Windows
│   ├── build_context.py                  # Biên dịch gói ngữ cảnh chọn lọc trước khi viết chương N
│   ├── check_chapter.py                  # Kiểm tra độ dài, convert-ese, sáo ngữ, nhịp & thủy chữ
│   ├── check_project.py                  # Kiểm toán canon, phục bút >30 ch, người chết, lặp kết
│   └── export_book.py                    # Xuất EPUB 3 / TXT sạch / TTS-ready TXT (stdlib thuần)
└── tests/
    ├── test_check_chapter.py             # Unit test cho config_loader & check_chapter
    ├── test_project_tools.py             # Unit test cho build_context, check_project & export_book
    ├── scenarios.md                      # 3 kịch bản kiểm thử áp lực
    └── tdd-log.md                        # Nhật ký kiểm thử RED -> GREEN -> REFACTOR
```

## Cài đặt nhanh

Sao chép các thành phần runtime (`SKILL.md`, `references/`, `scripts/`) vào thư mục skill của agent (ví dụ `~/.gemini/config/skills/chinese-novel-writer/` hoặc `~/.agents/skills/chinese-novel-writer/`).

## Công cụ dòng lệnh (Python 3.12+ stdlib thuần)

```bash
# 1. Gom gói ngữ cảnh gọn trước khi viết chương tiếp theo
python scripts/build_context.py <project_dir>

# 2. Kiểm tra một chương (tự nhận novel.config.json hoặc mặc định dai-chuong 3.500-5.000 chữ)
python scripts/check_chapter.py <project_dir>/chapters/chuong-001.md
python scripts/check_chapter.py <project_dir>/chapters/chuong-001.md --profile standard --json

# 3. Kiểm toán toàn dự án (mỗi 10 chương hoặc cuối Arc)
python scripts/check_project.py <project_dir>

# 4. Xuất sách đọc thử hoặc file sạch nghe TTS
python scripts/export_book.py <project_dir> --format epub
python scripts/export_book.py <project_dir> --format tts --from 1 --to 20
```
