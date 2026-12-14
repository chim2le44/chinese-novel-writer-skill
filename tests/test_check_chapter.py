"""Unit tests for scripts/check_chapter.py."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT_PATH = REPO_ROOT / "scripts" / "check_chapter.py"

sys.path.insert(0, str(REPO_ROOT / "scripts"))
import check_chapter  # noqa: E402


def make_prose(word_target: int, ending: str = "Hắn rút kiếm đặt ngang bàn, ánh mắt khóa chặt vào phong thư vừa mở.") -> str:
    """Generate clean Vietnamese-like paragraphs totaling approximately word_target words."""
    units = [
        "Ngọn đèn dầu trên bàn gỗ khẽ rung khi gió đêm lùa qua khe cửa hẹp ngoài hành lang.",
        "Trần Mặc đặt chén trà nguội xuống khay sứ, nghe tiếng bước chân dừng lại ngay bậc thềm đá.",
        "- Sư huynh đến muộn hơn nửa canh giờ.",
        "Bùi Thanh không đáp ngay, chỉ đặt phong thư niêm sáp đỏ lên mặt bàn trước khi ngồi xuống ghế trúc.",
        "Ánh lửa hắt lên dấu triện nứt ở góc bì thư khiến sắc mặt cả hai người trong phòng đều trầm xuống.",
    ]
    paragraphs = ["# Chương 1: Phong thư niêm sáp", ""]
    words = 0
    idx = 0
    while words + 20 < word_target:
        line = units[idx % len(units)]
        paragraphs.append(line)
        paragraphs.append("")
        words += len(line.split())
        idx += 1
    paragraphs.append(ending)
    return "\n".join(paragraphs)


class CheckChapterTests(unittest.TestCase):
    def test_clean_chapter_passes(self) -> None:
        text = make_prose(2200)
        result = check_chapter.analyze_chapter(text)
        self.assertEqual(result["status"], "PASS", result)
        self.assertEqual(result["fail_count"], 0)
        self.assertGreaterEqual(result["word_count"], 2000)
        self.assertLessEqual(result["word_count"], 3000)

    def test_short_chapter_fails(self) -> None:
        text = make_prose(1200)
        result = check_chapter.analyze_chapter(text)
        self.assertEqual(result["status"], "FAIL")
        categories = {i["category"] for i in result["issues"] if i["severity"] == "FAIL"}
        self.assertIn("length", categories)

    def test_long_chapter_fails(self) -> None:
        text = make_prose(3500)
        result = check_chapter.analyze_chapter(text)
        self.assertEqual(result["status"], "FAIL")
        categories = {i["category"] for i in result["issues"] if i["severity"] == "FAIL"}
        self.assertIn("length", categories)

    def test_convert_ese_fails(self) -> None:
        text = make_prose(2100) + "\n\nHắn nhìn xem hắn một hồi bán thưởng rồi mới gật đầu."
        result = check_chapter.analyze_chapter(text)
        self.assertEqual(result["status"], "FAIL")
        msgs = [i["message"] for i in result["issues"] if i["category"] == "convert-ese"]
        self.assertTrue(any("bán thưởng" in m for m in msgs))
        self.assertTrue(any("nhìn xem hắn" in m for m in msgs))

    def test_meaningless_ending_fails(self) -> None:
        text = make_prose(
            2100,
            ending="Hắn ngẩng đầu nhìn trăng, biết rằng từ khoảnh khắc đó, mọi thứ chỉ mới bắt đầu.",
        )
        result = check_chapter.analyze_chapter(text)
        self.assertEqual(result["status"], "FAIL")
        categories = {i["category"] for i in result["issues"] if i["severity"] == "FAIL"}
        self.assertIn("meaningless-ending", categories)

    def test_mid_sentence_dashes_flagged_while_dialogue_hyphen_ignored(self) -> None:
        text = (
            make_prose(2100)
            + "\n\n- Ngươi định rời đi thật sao?\n\n"
            + "Cánh cửa — vốn đã mục nát từ lâu — bật mở khiến gã — kẻ canh gác — giật mình."
        )
        result = check_chapter.analyze_chapter(text)
        dash_issues = [i for i in result["issues"] if i["category"] == "dashes"]
        self.assertEqual(len(dash_issues), 4)
        self.assertTrue(all(i["severity"] == "FAIL" for i in dash_issues))

        # Dialogue lines alone with '- ' should produce zero dash issues.
        clean_dialogue = make_prose(2100) + "\n\n- Đi thôi.\n\n- Chờ đã."
        clean_res = check_chapter.analyze_chapter(clean_dialogue)
        self.assertFalse(any(i["category"] == "dashes" for i in clean_res["issues"]))

    def test_cli_exit_codes_and_json_output(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            good_path = Path(tmpdir) / "good.md"
            bad_path = Path(tmpdir) / "bad.md"
            good_path.write_text(make_prose(2200), encoding="utf-8")
            bad_path.write_text(make_prose(1200), encoding="utf-8")

            good_proc = subprocess.run(
                [sys.executable, str(SCRIPT_PATH), str(good_path), "--json"],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertEqual(good_proc.returncode, 0, good_proc.stderr)
            good_data = json.loads(good_proc.stdout)
            self.assertEqual(good_data["status"], "PASS")

            bad_proc = subprocess.run(
                [sys.executable, str(SCRIPT_PATH), str(bad_path)],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertEqual(bad_proc.returncode, 1)
            self.assertIn("Status: FAIL", bad_proc.stdout)


if __name__ == "__main__":
    unittest.main()
