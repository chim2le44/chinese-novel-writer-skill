"""Unit tests for build_context.py, check_project.py, and export_book.py."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = REPO_ROOT / "scripts"

sys.path.insert(0, str(SCRIPTS_DIR))
sys.path.insert(0, str(REPO_ROOT / "tests"))
import build_context  # noqa: E402
import check_project  # noqa: E402
import export_book  # noqa: E402
from test_check_chapter import make_prose  # noqa: E402


def scaffold_sample_project(root: Path, profile: str = "standard") -> None:
    (root / "novel.config.json").write_text(
        json.dumps({"title": "Thanh Vân Lục", "author": "Thử Nghiệm", "profile": profile}, ensure_ascii=False),
        encoding="utf-8",
    )
    (root / "bible").mkdir()
    (root / "arcs").mkdir()
    (root / "chapters").mkdir()

    (root / "bible" / "world-rules.md").write_text(
        "# World Rules: Thanh Vân Lục\n\n"
        "- **Thể loại:** Tiên hiệp\n\n"
        "## Từ điển thuật ngữ\n"
        "- **Thanh Vân Tông**: Tông môn chính phái\n"
        "- **Tụ Khí Đan**: Đan dược luyện khí\n",
        encoding="utf-8",
    )
    (root / "bible" / "mc-sheet.md").write_text(
        "# MC Sheet: Lâm Trạch\n- **Cảnh giới:** Luyện Khí tầng ba\n",
        encoding="utf-8",
    )
    (root / "bible" / "characters.md").write_text(
        "# Characters Registry\n\n"
        "## Đang hoạt động trong Arc hiện tại\n"
        "### Bùi Thanh\n- **Vai trò:** Sư huynh kho than\n\n"
        "## Tạm vắng mặt\n"
        "- **Lý Huyền** (Lần cuối: Ch. 1): Đang bế quan ở nội môn\n\n"
        "## Đã chết / Đã loại khỏi mạch\n"
        "- **Chu Viễn [Đã chết]** (Chết tại Ch. 2): Bị Chấp Pháp Đường xử tử\n",
        encoding="utf-8",
    )
    (root / "continuity.md").write_text(
        "# Continuity Ledger\n\n"
        "## Trạng thái hiện tại\n- Đang ở Tây Viện sau giờ Tý.\n\n"
        "## Bảng theo dõi phục bút đang mở\n"
        "| ID | Chương gieo | Chi tiết phục bút | Thuộc Arc | Trạng thái | Ghi chú |\n"
        "| --- | --- | --- | --- | --- | --- |\n"
        "| PB-01 | Chương 001 | Mảnh ngọc đen dưới đáy lò | Arc 1 | Đang mở | Cần giải đáp |\n"
        "| PB-02 | Chương 001 | Lệnh bài vỡ trong giếng nước | Arc 3 | Đang mở | Dài hạn |\n",
        encoding="utf-8",
    )
    (root / "arcs" / "arc-01.md").write_text(
        "# Arc 01: Ngoại Môn Khảo Hạch\n"
        "- **Mục tiêu Arc:** Thoát kiếp gác lò\n\n"
        "## Danh sách chương\n"
        "- **Chương 001 - Đáy lò nứt** (Loại áp lực: Đấu trí)\n"
        "  - **Kiểu kết chương:** Hành động bất khả nghịch\n"
        "- **Chương 002 - Khóa hộc xỉ** (Loại áp lực: Chiến đấu)\n"
        "  - **Kiểu kết chương:** Lộ thông tin\n"
        "- **Chương 003 - Chấp Pháp Đường** (Loại áp lực: Đấu trí)\n"
        "  - Cảnh 1: Đối chất tại sân đá.\n"
        "  - **Kiểu kết chương:** Lời thoại ép thế\n",
        encoding="utf-8",
    )


class ProjectToolsTests(unittest.TestCase):
    def test_build_context_snapshot_resume_and_delta_modes(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            scaffold_sample_project(root, profile="dai-chuong")
            (root / "chapters" / "chuong-001.md").write_text(make_prose(3800, scenes=4), encoding="utf-8")
            (root / "chapters" / "chuong-002.md").write_text(
                make_prose(3800, scenes=4, ending="Cánh cửa đá đóng sập lại ngay sau lưng Lâm Trạch."),
                encoding="utf-8",
            )

            # 1. Save compact snapshot (<= 700 words)
            snap_path, snap_wc = build_context.save_snapshot(root)
            self.assertTrue(snap_path.is_file())
            self.assertLessEqual(snap_wc, build_context.SNAPSHOT_WORD_CAP)
            snap_txt = snap_path.read_text(encoding="utf-8")
            self.assertIn("Bùi Thanh", snap_txt)
            self.assertNotIn("Lý Huyền", snap_txt)
            self.assertNotIn("Chu Viễn [Đã chết]", snap_txt)

            # 2. Resume mode (<= 1,100 words, includes snapshot + Ch. 3 beat + Ch. 2 tail)
            resume_pkt = build_context.build_context(root, mode="resume")
            self.assertLessEqual(build_context.count_words(resume_pkt), build_context.RESUME_WORD_CAP)
            self.assertIn("Briefing Chương 003 (resume", resume_pkt)
            self.assertIn("Bùi Thanh", resume_pkt)
            self.assertIn("PB-01", resume_pkt)
            self.assertIn("Đối chất tại sân đá", resume_pkt)
            self.assertIn("Cánh cửa đá đóng sập lại ngay sau lưng Lâm Trạch.", resume_pkt)

            # 3. Delta mode (same thread: zero repetition of world-rules, cast, or previous tail; shows ONLY new state diff)
            (root / "bible" / "mc-sheet.md").write_text(
                "# MC Sheet: Lâm Trạch\n- **Cảnh giới:** Luyện Khí tầng ba\n- **Thương tích:** Rách vai trái do kình phong\n",
                encoding="utf-8",
            )
            delta_pkt = build_context.build_context(root, mode="delta")
            self.assertIn("Briefing Chương 003 (delta", delta_pkt)
            self.assertIn("Đối chất tại sân đá", delta_pkt)
            self.assertIn("Rách vai trái do kình phong", delta_pkt)
            self.assertIn("PB-01", delta_pkt)
            # Must NOT repeat static world rules, unchanged cast, or previous chapter prose
            self.assertNotIn("Tiên hiệp", delta_pkt)
            self.assertNotIn("Bùi Thanh", delta_pkt)
            self.assertNotIn("Cánh cửa đá đóng sập lại", delta_pkt)

    def test_check_project_detects_deceased_terminology_and_ending_monotony(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            scaffold_sample_project(root, profile="standard")

            (root / "chapters" / "chuong-001.md").write_text(
                make_prose(2300, scenes=3) + "\n\nThanh Vân Tông mở cửa khảo hạch.",
                encoding="utf-8",
            )
            (root / "chapters" / "chuong-002.md").write_text(
                make_prose(2300, scenes=3),
                encoding="utf-8",
            )
            # Ch. 3 introduces deceased Chu Viễn (died Ch. 2) AND terminology drift "Thanh Văn Tông"
            (root / "chapters" / "chuong-003.md").write_text(
                make_prose(2300, scenes=3) + "\n\nChu Viễn bước vào cổng Thanh Văn Tông đầy ngạo mạn.",
                encoding="utf-8",
            )
            # Ch. 4 clean latest chapter — Ch. 3 leak should STILL be caught!
            (root / "chapters" / "chuong-004.md").write_text(
                make_prose(2300, scenes=3),
                encoding="utf-8",
            )
            # Add 3 consecutive identical endings in arc-01.md
            (root / "arcs" / "arc-01.md").write_text(
                "# Arc 01\n## Danh sách chương\n"
                "- **Chương 001** (Loại áp lực: Đấu trí)\n  - **Kiểu kết chương:** Lời thoại ép thế\n"
                "- **Chương 002** (Loại áp lực: Chiến đấu)\n  - **Kiểu kết chương:** Lời thoại ép thế\n"
                "- **Chương 003** (Loại áp lực: Tài nguyên)\n  - **Kiểu kết chương:** Lời thoại ép thế\n",
                encoding="utf-8",
            )

            res = check_project.audit_project(root, recent=10)
            self.assertEqual(res["status"], "PASS", res)
            warns_joined = "\n".join(res["warns"])
            self.assertIn("Chu Viễn", warns_joined)
            self.assertIn("Ch.003", warns_joined)
            self.assertIn("Thanh Văn Tông", warns_joined)
            self.assertIn("Macro pacing monotony", warns_joined)

            # Verify --recent 1 skips Ch. 3 terminology drift while --all (recent=None) catches it
            res_recent1 = check_project.audit_project(root, recent=1)
            self.assertNotIn("Thanh Văn Tông", "\n".join(res_recent1["warns"]))
            self.assertIn("Chu Viễn", "\n".join(res_recent1["warns"]))  # deceased scan is ALWAYS full-range
            res_all = check_project.audit_project(root, recent=None)
            self.assertIn("Thanh Văn Tông", "\n".join(res_all["warns"]))

    def test_check_project_fails_on_missing_chapter_gap(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            scaffold_sample_project(root, profile="standard")
            (root / "chapters" / "chuong-001.md").write_text(make_prose(2300, scenes=3), encoding="utf-8")
            (root / "chapters" / "chuong-003.md").write_text(make_prose(2300, scenes=3), encoding="utf-8")

            res = check_project.audit_project(root)
            self.assertEqual(res["status"], "FAIL")
            self.assertTrue(any("Missing chapter numbers" in f for f in res["fails"]))

    def test_export_book_epub_txt_and_tts(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            scaffold_sample_project(root, profile="standard")
            sample_ch = (
                "# Chương 1: Khởi đầu\n\n"
                "Ngọn lửa **bùng lên** trong *gian lò* đá.\n\n"
                "* * *\n\n"
                "- Chạy mau!\n\n"
                "---\n**Trạng thái cuối chương (Chương 1):**\n- Không được xuất hiện trong sách.\n"
            )
            (root / "chapters" / "chuong-001.md").write_text(sample_ch, encoding="utf-8")

            # EPUB export
            epub_out = root / "dist" / "book.epub"
            proc_epub = subprocess.run(
                [sys.executable, str(SCRIPTS_DIR / "export_book.py"), str(root), "--format", "epub", "--out", str(epub_out)],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertEqual(proc_epub.returncode, 0, proc_epub.stderr)
            self.assertTrue(epub_out.is_file())
            with zipfile.ZipFile(epub_out, "r") as zf:
                names = zf.namelist()
                self.assertEqual(names[0], "mimetype")
                self.assertEqual(zf.getinfo("mimetype").compress_type, zipfile.ZIP_STORED)
                self.assertIn("META-INF/container.xml", names)
                self.assertIn("OEBPS/content.opf", names)
                self.assertIn("OEBPS/nav.xhtml", names)
                ch_xhtml = zf.read("OEBPS/ch0001.xhtml").decode("utf-8")
                self.assertIn("<strong>bùng lên</strong>", ch_xhtml)
                self.assertIn('<hr class="scene-break"/>', ch_xhtml)
                self.assertNotIn("Không được xuất hiện trong sách", ch_xhtml)

            # TTS export
            tts_out = root / "dist" / "book.tts.txt"
            proc_tts = subprocess.run(
                [sys.executable, str(SCRIPTS_DIR / "export_book.py"), str(root), "--format", "tts", "--out", str(tts_out)],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertEqual(proc_tts.returncode, 0, proc_tts.stderr)
            tts_text = tts_out.read_text(encoding="utf-8")
            self.assertIn("Ngọn lửa bùng lên trong gian lò đá.", tts_text)
            self.assertNotIn("**", tts_text)
            self.assertNotIn("* * *", tts_text)
            self.assertNotIn("Không được xuất hiện trong sách", tts_text)

    def test_package_gemini_zip_structure_and_lf_endings(self) -> None:
        sys.path.insert(0, str(REPO_ROOT / "tools"))
        import package_gemini_zip  # noqa: E402

        with tempfile.TemporaryDirectory() as tmpdir:
            out_zip = Path(tmpdir) / "gemini-skill.zip"
            built = package_gemini_zip.package_zip(REPO_ROOT, out_zip)
            self.assertTrue(built.is_file())
            with zipfile.ZipFile(built, "r") as zf:
                names = zf.namelist()
                self.assertIn("SKILL.md", names)
                self.assertLessEqual(len(names), 10)
                self.assertEqual(len(names), 6)
                for name in names:
                    self.assertNotIn("__pycache__", name)
                    self.assertFalse(name.startswith("tests/"))
                    data = zf.read(name)
                    self.assertNotIn(b"\r\n", data, f"CRLF found in {name}")


if __name__ == "__main__":
    unittest.main()
