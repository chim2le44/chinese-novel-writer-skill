"""Unit tests for scripts/config_loader.py and scripts/check_chapter.py."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = REPO_ROOT / "scripts"
SCRIPT_PATH = SCRIPTS_DIR / "check_chapter.py"

sys.path.insert(0, str(SCRIPTS_DIR))
import check_chapter  # noqa: E402


def make_prose(
    word_target: int,
    *,
    scenes: int = 4,
    include_dialogue: bool = True,
    ending: str = "Hắn rút kiếm đặt ngang bàn, ánh mắt khóa chặt vào phong thư vừa mở.",
) -> str:
    """Generate clean, varied-cadence Vietnamese paragraphs totaling roughly word_target words."""
    narration_units = [
        "Ngọn đèn dầu trên bàn gỗ khẽ rung khi gió đêm lùa qua khe cửa hẹp ngoài hành lang dài.",
        "Trần Mặc đặt chén trà nguội xuống khay sứ. Đêm lạnh buốt.",
        "Ánh lửa hắt lên dấu triện nứt ở góc bì thư khiến sắc mặt cả hai người trong gian phòng đá đều trầm xuống, chẳng ai buồn chạm vào tách trà đã nguội từ đầu canh hai.",
        "Ngoài bậc tam cấp, tiếng guốc gỗ nện dồn dập rồi dừng hẳn trước cổng viện phủ đầy rêu xanh.",
        "Bùi Thanh xoay nhẹ chiếc nhẫn sắt trên ngón cái, mắt không rời khỏi cuốn sổ thu chi cũ nát đang mở dở cạnh ngọn nến leo lét.",
    ]
    dialogue_units = [
        '- Sư huynh đến muộn hơn nửa canh giờ, sổ kho ngoại viện vừa khóa niêm xong.',
        '"Ngươi tưởng hai tờ phiếu than kia đủ che mắt Chấp Sự Đường sao?" Bùi Thanh hạ thấp giọng, đặt phong thư niêm sáp đỏ lên mép bàn.',
        '- Đủ hay không, sáng mai mở hộc xỉ sẽ rõ ngay thôi.',
    ]

    paragraphs = ["# Chương 1: Phong thư niêm sáp", ""]
    per_scene = max(200, word_target // max(1, scenes))
    total_words = 0
    idx = 0

    for sc in range(scenes):
        sc_words = 0
        while sc_words + 25 < per_scene and total_words + 25 < word_target:
            if include_dialogue and idx % 3 == 1:
                line = dialogue_units[(idx // 3) % len(dialogue_units)]
            else:
                line = narration_units[idx % len(narration_units)]
            paragraphs.append(line)
            paragraphs.append("")
            w = check_chapter.count_words(line)
            sc_words += w
            total_words += w
            idx += 1
        if sc < scenes - 1:
            paragraphs.append("* * *")
            paragraphs.append("")

    paragraphs.append(ending)
    return "\n".join(paragraphs)


class CheckChapterTests(unittest.TestCase):
    def test_default_dai_chuong_profile_passes(self) -> None:
        cfg = check_chapter.load_chapter_config()
        self.assertEqual(cfg.profile, "dai-chuong")
        text = make_prose(4100, scenes=4)
        result = check_chapter.analyze_chapter(text, cfg)
        self.assertEqual(result["status"], "PASS", result)
        self.assertEqual(result["fail_count"], 0)
        self.assertEqual(result["warn_count"], 0, result["issues"])
        self.assertGreaterEqual(result["word_count"], 3500)
        self.assertLessEqual(result["word_count"], 5000)
        # Compact output is strictly 1 line when PASS with 0 warnings
        report = check_chapter.format_report(result, Path("chuong-001.md"))
        self.assertEqual(len(report.splitlines()), 1)

    def test_standard_and_sieu_dai_profiles(self) -> None:
        std_cfg = check_chapter.load_chapter_config(profile="standard")
        res_ok = check_chapter.analyze_chapter(make_prose(2400, scenes=3), std_cfg)
        self.assertEqual(res_ok["status"], "PASS", res_ok)

        res_short = check_chapter.analyze_chapter(make_prose(1200, scenes=2), std_cfg)
        self.assertEqual(res_short["status"], "FAIL")

        res_long = check_chapter.analyze_chapter(make_prose(3600, scenes=4), std_cfg)
        self.assertEqual(res_long["status"], "FAIL")

        sieu_cfg = check_chapter.load_chapter_config(profile="sieu-dai")
        res_sieu = check_chapter.analyze_chapter(make_prose(5500, scenes=5), sieu_cfg)
        self.assertEqual(res_sieu["status"], "PASS", res_sieu)

    def test_hard_convert_ese_and_meaningless_ending_fail(self) -> None:
        cfg = check_chapter.load_chapter_config(profile="standard")
        bad_convert = make_prose(2200, scenes=3) + "\n\nHắn nhìn xem hắn một hồi bán thưởng rồi mới gật đầu."
        res1 = check_chapter.analyze_chapter(bad_convert, cfg)
        self.assertEqual(res1["status"], "FAIL")
        self.assertTrue(any(i["category"] == "convert-ese" for i in res1["issues"]))

        bad_end = make_prose(
            2200,
            scenes=3,
            ending="Hắn ngẩng đầu nhìn trăng, biết rằng từ khoảnh khắc đó, mọi thứ chỉ mới bắt đầu.",
        )
        res2 = check_chapter.analyze_chapter(bad_end, cfg)
        self.assertEqual(res2["status"], "FAIL")
        self.assertTrue(any(i["category"] == "meaningless-ending" for i in res2["issues"]))

    def test_density_normalized_soft_convert_and_cliches(self) -> None:
        # 2x "thời điểm" in 4,200 words = 0.48/1k (< 0.8/1k) -> should NOT warn
        dai_cfg = check_chapter.load_chapter_config(profile="dai-chuong")
        long_text = (
            make_prose(4200, scenes=4)
            + "\n\nĐến thời điểm giao ca, ngọn đèn dầu vẫn sáng.\n\nVào thời điểm đó, cổng viện đóng chặt."
        )
        res_long = check_chapter.analyze_chapter(long_text, dai_cfg)
        self.assertFalse(any(i["category"] == "soft-convert" for i in res_long["issues"]))

        # 3 clichés in 2,100 words = 1.43/1k (>= 1.0/1k) -> FAIL
        std_cfg = check_chapter.load_chapter_config(profile="standard")
        cliche_heavy = (
            make_prose(2100, scenes=3)
            + "\n\nHắn hít một hơi thật sâu, đồng tử co rút mạnh, rồi khóe môi nhếch lên lạnh nhạt."
        )
        res_cliche = check_chapter.analyze_chapter(cliche_heavy, std_cfg)
        self.assertEqual(res_cliche["status"], "FAIL")
        self.assertTrue(any(i["category"] == "ai-tells" and i["severity"] == "FAIL" for i in res_cliche["issues"]))

    def test_dashes_vs_dialogue_and_numeric_range(self) -> None:
        cfg = check_chapter.load_chapter_config(profile="standard")
        allowed = (
            make_prose(2200, scenes=3)
            + "\n\n- Đi thôi, khoảng 20–30 trượng nữa là tới khe đá.\n\n- Giữ chặt đèn."
        )
        res_allowed = check_chapter.analyze_chapter(allowed, cfg)
        self.assertFalse(any(i["category"] == "dashes" for i in res_allowed["issues"]))

        forbidden = make_prose(2200, scenes=3) + "\n\nCánh cửa — vốn đã mục nát — bật mở bất ngờ."
        res_bad = check_chapter.analyze_chapter(forbidden, cfg)
        self.assertEqual(res_bad["status"], "FAIL")
        self.assertTrue(any(i["category"] == "dashes" for i in res_bad["issues"]))

    def test_anti_thuy_chu_telemetry_warns_low_dialogue_and_missing_scene_breaks(self) -> None:
        cfg = check_chapter.load_chapter_config(profile="dai-chuong")
        monologue_blob = make_prose(4000, scenes=1, include_dialogue=False)
        res = check_chapter.analyze_chapter(monologue_blob, cfg)
        warn_cats = {i["category"] for i in res["issues"] if i["severity"] == "WARN"}
        self.assertIn("pacing", warn_cats)
        self.assertIn("scene-balance", warn_cats)

    def test_strips_trailing_state_block_and_reads_project_config(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / "novel.config.json").write_text(
                json.dumps({"profile": "standard", "title": "Test"}),
                encoding="utf-8",
            )
            ch_dir = root / "chapters"
            ch_dir.mkdir()
            ch_path = ch_dir / "chuong-001.md"
            text_with_state = (
                make_prose(2300, scenes=3)
                + "\n\n---\n**Trạng thái cuối chương (Chương 1):**\n- Mọi thứ chỉ mới bắt đầu (metadata ignored).\n"
            )
            ch_path.write_text(text_with_state, encoding="utf-8")

            proc = subprocess.run(
                [sys.executable, str(SCRIPT_PATH), str(ch_path), "--json"],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)
            data = json.loads(proc.stdout)
            self.assertEqual(data["profile"], "standard")
            self.assertEqual(data["status"], "PASS")


if __name__ == "__main__":
    unittest.main()
