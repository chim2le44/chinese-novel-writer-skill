# chinese-novel-writer

Skill viết tiểu thuyết phong cách Trung Quốc (tiên hiệp, huyền huyễn, cổ đại, đô thị, ngôn tình, vô hạn lưu) bằng tiếng Việt mượt theo từng chương.

## Điểm cốt lõi

- **Độ dài vừa đủ (2.000 – 3.000 chữ/chương):** Dự trù sẵn 2–3 cảnh nhân quả trước khi viết và kiểm tra bằng script thay vì ước lượng bằng mắt.
- **Tránh kết thúc vô nghĩa (2 tầng):** Kết chương phải đổi cục diện bằng 1 trong 4 dạng cụ thể (hành động không rút lại, lật thông tin, biến cố nhân quả, thoại ép thế); kết hồi/truyện phải đối chiếu bảng phục bút để trả đủ tuyến treo.
- **Khử sạch văn convert & sáo ngữ AI:** Bộ lọc ngôn ngữ theo thể loại, kiểm tra `xưng hô` tôn ti và bắt buộc qua lượt rà `humanizer`.
- **Quản lý mạch dài kỳ:** Tự tạo và cập nhật `story-bible.md`, `outline.md`, `continuity.md` + `chapters/chuong-NNN.md` trong workspace (tự rút gọn sang chế độ chat nếu không có workspace).

## Cấu trúc thư mục

```text
chinese-novel-writer-skill/
├── SKILL.md                              # Hướng dẫn & hợp đồng chương cho agent
├── references/
│   ├── prose-and-anti-patterns.md        # Bảng xưng hô, lọc văn convert, mẫu kết chương
│   └── story-templates.md                # Mẫu story-bible, outline, continuity + phục bút
├── scripts/
│   └── check_chapter.py                  # Kiểm tra số chữ, dấu gạch ngang, convert-ese, sáo ngữ
└── tests/
    ├── test_check_chapter.py             # Unit test cho script kiểm tra
    ├── scenarios.md                      # 3 kịch bản kiểm thử áp lực
    └── tdd-log.md                        # Nhật ký kiểm thử RED -> GREEN -> REFACTOR
```

## Cài đặt nhanh

Sao chép các thành phần runtime (`SKILL.md`, `references/`, `scripts/`) vào thư mục skill của agent (ví dụ `~/.gemini/config/skills/chinese-novel-writer/` hoặc `~/.agents/skills/chinese-novel-writer/`).

## Kiểm tra một chương bằng CLI

Yêu cầu Python 3.12+ (chỉ dùng thư viện chuẩn):

```bash
python scripts/check_chapter.py chapters/chuong-001.md
```

Tùy chọn:
- `--min-words 2000` / `--max-words 3000`: ngưỡng chữ mục tiêu
- `--soft-min 1900` / `--soft-max 3200`: ngưỡng cứng trước khi báo `FAIL`
- `--json`: xuất kết quả dạng JSON
