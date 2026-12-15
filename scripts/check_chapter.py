#!/usr/bin/env python3
"""Mechanical & anti-thủy-chữ quality checker for Vietnamese Chinese-style novel chapters.

Checks:
1. Exact Vietnamese word count against active profile (default: dai-chuong 3,500-5,000 words)
   or novel.config.json / CLI overrides.
2. Mid-sentence em-dashes, en-dashes, and spaced double hyphens (allowing dialogue openers
   and numeric ranges like 20–30).
3. Hard convert-ese phrases (FAIL) and density-normalized soft convert-ese (WARN per 1k words).
4. Density-normalized stock AI / webnovel clichés and forbidden meaningless endings.
5. Anti-thủy-chữ telemetry: dialogue-to-narration ratio, scene-break balance (* * *),
   two-tier mobile paragraph length, sentence cadence monotony, and repeated openers.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from config_loader import (  # noqa: E402
    PROFILES,
    ChapterConfig,
    configure_utf8_stdout,
    load_chapter_config,
)

MOBILE_PARAGRAPH_WORDS = 100
MAX_PARAGRAPH_WORDS = 180
MIN_DIALOGUE_RATIO = 0.15
MAX_DIALOGUE_RATIO = 0.72
SOFT_CONVERT_DENSITY_PER_1K = 0.8
CLICHE_FAIL_DENSITY_PER_1K = 1.0

HARD_CONVERT_PATTERNS: tuple[tuple[str, str], ...] = (
    (r"(?<!\w)bán\s+thưởng(?!\w)", "bán thưởng"),
    (r"(?<!\w)hảo\s+gia\s+hỏa(?!\w)", "hảo gia hỏa"),
    (r"(?<!\w)bất\s+quá(?!\w)", "bất quá"),
    (r"(?<!\w)nhưng\s+mà\s+là(?!\w)", "nhưng mà là"),
    (r"(?<!\w)cái\s+gì\s+quỷ(?!\w)", "cái gì quỷ"),
    (r"(?<!\w)trực\s+tiếp\s+chính\s+là(?!\w)", "trực tiếp chính là"),
    (r"(?<!\w)cư\s+nhiên(?!\w)", "cư nhiên"),
    (r"(?<!\w)dĩ\s+nhiên\s+là(?!\w)", "dĩ nhiên là"),
    (r"(?<!\w)tựa\s+hồ\s+là(?!\w)", "tựa hồ là"),
    (r"(?<!\w)bỗng\s+nhiên\s+ở\s+giữa(?!\w)", "bỗng nhiên ở giữa"),
    (r"(?<!\w)lập\s+tức\s+(?:liền|chính\s+là)(?!\w)", "lập tức liền/chính là"),
    (r"(?<!\w)sau\s+một\s+lát\s+công\s+phu(?!\w)", "sau một lát công phu"),
    (r"(?<!\w)nhìn\s+xem\s+(?:hắn|nàng|y|gã|ngươi|ta)(?!\w)", "nhìn xem [đại từ]"),
    (r"(?<!\w)một\s+bộ\b[^.\n]{0,40}\bbộ\s+dáng(?!\w)", "một bộ ... bộ dáng"),
    (r"(?<!\w)lộ\s+ra\s+một\s+tia(?!\w)", "lộ ra một tia"),
    (r"(?<!\w)nhịn\s+không\s+được\s+mà(?!\w)", "nhịn không được mà"),
    (r"(?<!\w)một\s+cái\s+(?:tiếng|ánh\s+mắt|nụ\s+cười)(?!\w)", "một cái tiếng/ánh mắt/nụ cười"),
    (r"(?<!\w)còn\s+không\s+đợi\s+(?:hắn|nàng|y|gã)(?!\w)", "còn không đợi [đại từ]"),
)

SOFT_CONVERT_PATTERNS: tuple[tuple[str, str], ...] = (
    (r"(?<!\w)không\s+khỏi(?!\w)", "không khỏi"),
    (r"(?<!\w)thời\s+điểm(?!\w)", "thời điểm"),
    (r"(?<!\w)trong\s+lòng\s+thầm\s+nghĩ(?!\w)", "trong lòng thầm nghĩ"),
    (r"(?<!\w)cũng\s+không\s+phải\s+là(?!\w)", "cũng không phải là"),
    (r"(?<!\w)trực\s+tiếp\s+liền(?!\w)", "trực tiếp liền"),
    (r"(?<!\w)vô\s+luận(?!\w)", "vô luận"),
    (r"(?<!\w)như\s+có\s+điều\s+suy\s+nghĩ(?!\w)", "như có điều suy nghĩ"),
    (r"(?<!\w)(?:tùy\s+)?theo\s+tiếng\s+nói(?!\w)", "tùy theo tiếng nói"),
    (r"(?<!\w)đem\b[^.\n]{1,35}\b(?:đặt|thả|cất|nắm|thu|bỏ|giấu)(?!\w)", "đem [vật] [động từ]"),
    (r"(?<!\w)người\s+nào\s+đó(?!\w)", "người nào đó"),
)

CLICHE_PATTERNS: tuple[tuple[str, str], ...] = (
    (r"(?<!\w)hít\s+(?:một\s+hơi\s+thật\s+sâu|vào\s+một\s+ngụm\s+khí\s+lạnh)(?!\w)", "hít một hơi thật sâu / khí lạnh"),
    (r"(?<!\w)luồng\s+điện\s+chạy\s+dọc\s+sống\s+lưng(?!\w)", "luồng điện chạy dọc sống lưng"),
    (r"(?<!\w)đồng\s+tử\s+(?:co\s+rút|chợt\s+co)(?!\w)", "đồng tử co rút"),
    (r"(?<!\w)khóe\s+(?:môi|miệng)\s+(?:nhếch|cong)\s+lên(?!\w)", "khóe môi nhếch/cong lên"),
    (r"(?<!\w)siết\s+chặt\s+nắm\s+tay(?!\w)", "siết chặt nắm tay"),
    (r"(?<!\w)tim\s+đập\s+lỡ\s+một\s+nhịp(?!\w)", "tim đập lỡ một nhịp"),
    (r"(?<!\w)toàn\s+thân\s+run\s+lên\s+bần\s+bật(?!\w)", "toàn thân run lên bần bật"),
    (r"(?<!\w)ánh\s+mắt\s+(?:sắc\s+như\s+dao|lóe\s+lên\s+tia)(?!\w)", "ánh mắt sắc như dao / lóe tia"),
    (r"(?<!\w)(?:trong\s+)?ánh\s+mắt\s+(?:đầy\s+)?kinh\s+hãi(?!\w)", "ánh mắt kinh hãi"),
    (r"(?<!\w)(?:mí\s+mắt\s+giật\s+liên\s+hồi|khóe\s+mắt\s+giật\s+giật)(?!\w)", "mí mắt / khóe mắt giật"),
    (r"(?<!\w)thở\s+ra\s+một\s+hơi\s+nặng\s+nề(?!\w)", "thở ra một hơi nặng nề"),
    (r"(?<!\w)không\s+khí\s+như\s+đông\s+cứng(?!\w)", "không khí như đông cứng"),
    (r"(?<!\w)không\s+phải\s+[^\n.!?]{1,70}\s+mà\s+là(?!\w)", "không phải X mà là Y"),
    (r"(?<!\w)không\s+chỉ\s+[^\n.!?]{1,70}\s+mà\s+còn(?!\w)", "không chỉ X mà còn Y"),
    (r"(?<!\w)đây\s+không\s+phải\s+[^\n.!?]{1,60}\s+đây\s+là(?!\w)", "đây không phải X đây là Y"),
    (r"(?<!\w)suy\s+cho\s+cùng(?!\w)", "suy cho cùng"),
)

FORBIDDEN_ENDING_PATTERNS: tuple[tuple[str, str], ...] = (
    (r"bánh\s+xe\s+vận\s+mệnh", "bánh xe vận mệnh"),
    (r"mọi\s+(?:chuyện|thứ)\s+chỉ\s+mới\s+bắt\s+đầu", "mọi thứ/chuyện chỉ mới bắt đầu"),
    (r"chỉ\s+(?:mới\s+)?là\s+khởi\s+đầu", "chỉ mới là khởi đầu"),
    (r"câu\s+chuyện\s+thực\s+sự\s+mới\s+bắt\s+đầu", "câu chuyện thực sự mới bắt đầu"),
    (r"mọi\s+thứ\s+đã\s+thay\s+đổi", "mọi thứ đã thay đổi"),
    (r"con\s+đường\s+phía\s+trước", "con đường phía trước"),
    (r"thử\s+thách\s+thật\s+sự", "thử thách thật sự"),
    (r"từ\s+khoảnh\s+khắc\s+đó", "từ khoảnh khắc đó"),
    (r"một\s+chương\s+mới", "một chương mới"),
    (r"chìm\s+vào\s+giấc\s+ngủ", "chìm vào giấc ngủ"),
    (r"kết\s+thúc\s+một\s+ngày", "kết thúc một ngày"),
    (r"tắt\s+đèn\s+đi\s+ngủ", "tắt đèn đi ngủ"),
    (r"một\s+bóng\s+đen\s+lướt\s+qua", "một bóng đen lướt qua"),
    (r"mỉm\s+cười\s+đầy\s+ẩn\s+ý", "mỉm cười đầy ẩn ý"),
    (r"bóng\s+lưng\s+khuất\s+dần", "bóng lưng khuất dần"),
    (r"không\s+biết\s+rằng", "không biết rằng"),
)

SCENE_BREAK_RE = re.compile(r"^\s*(?:\*\s*\*\s*\*|---)\s*$")
WORD_RE = re.compile(r"[^\W_]+(?:['’-][^\W_]+)*", re.UNICODE)
QUOTED_SPEECH_RE = re.compile(r'["“«]([^"”»\n]+)["”»]')
DIALOGUE_LINE_RE = re.compile(r"^\s*[-—–]\s+\S")
DOUBLE_HYPHEN_RE = re.compile(r"(?<!-)\s--\s(?!-)")


@dataclass
class Issue:
    severity: str  # "FAIL" or "WARN"
    category: str
    line: int | None
    message: str


def strip_metadata(text: str) -> tuple[str, list[tuple[int, str]]]:
    """Remove YAML frontmatter, HTML comments, leading chapter title, and trailing state block."""
    lines = text.splitlines()
    start_idx = 0

    if lines and lines[0].strip() == "---":
        for idx in range(1, len(lines)):
            if lines[idx].strip() == "---":
                start_idx = idx + 1
                break

    body_lines: list[tuple[int, str]] = []
    in_comment = False
    skipped_title = False

    for idx in range(start_idx, len(lines)):
        line = lines[idx]
        # Strip inline/multi-line HTML comments
        current = line
        while True:
            if in_comment:
                end_pos = current.find("-->")
                if end_pos == -1:
                    current = ""
                    break
                current = current[end_pos + 3 :]
                in_comment = False
            else:
                start_pos = current.find("<!--")
                if start_pos == -1:
                    break
                end_pos = current.find("-->", start_pos + 4)
                if end_pos == -1:
                    current = current[:start_pos]
                    in_comment = True
                    break
                current = current[:start_pos] + current[end_pos + 3 :]

        stripped = current.strip()
        if re.match(r"^(?:\*{0,2}Trạng\s+thái\s+cuối\s+chương|#{1,4}\s*Cập\s+nhật\s+.*continuity)", stripped, re.IGNORECASE):
            while body_lines and not body_lines[-1][1].strip():
                body_lines.pop()
            if body_lines and body_lines[-1][1].strip() == "---":
                body_lines.pop()
            break

        if not skipped_title and stripped:
            skipped_title = True
            if stripped.startswith("#"):
                continue

        body_lines.append((idx + 1, current))

    body_text = "\n".join(line for _, line in body_lines)
    return body_text, body_lines


def count_words(text: str) -> int:
    return len(WORD_RE.findall(text))


def split_paragraphs(body_lines: list[tuple[int, str]]) -> list[tuple[int, str]]:
    paragraphs: list[tuple[int, str]] = []
    buf: list[str] = []
    start_line: int | None = None

    for lineno, line in body_lines:
        stripped = line.strip()
        if not stripped or SCENE_BREAK_RE.match(stripped):
            if buf and start_line is not None:
                paragraphs.append((start_line, " ".join(buf)))
                buf = []
                start_line = None
            continue
        if start_line is None:
            start_line = lineno
        buf.append(stripped)

    if buf and start_line is not None:
        paragraphs.append((start_line, " ".join(buf)))
    return paragraphs


def compute_dialogue_ratio(paragraphs: list[tuple[int, str]], total_words: int) -> float:
    if total_words <= 0:
        return 0.0
    dialogue_words = 0
    for _, para in paragraphs:
        if DIALOGUE_LINE_RE.match(para):
            dialogue_words += count_words(para)
        else:
            for m in QUOTED_SPEECH_RE.finditer(para):
                dialogue_words += count_words(m.group(1))
    return min(1.0, dialogue_words / total_words)


def compute_scene_stats(body_lines: list[tuple[int, str]]) -> tuple[int, list[int]]:
    """Return (scene_break_count, list_of_word_counts_per_scene)."""
    scene_breaks = 0
    scenes: list[list[str]] = [[]]
    for _, line in body_lines:
        stripped = line.strip()
        if SCENE_BREAK_RE.match(stripped):
            if scenes[-1]:
                scene_breaks += 1
                scenes.append([])
            continue
        if stripped:
            scenes[-1].append(stripped)
    scene_word_counts = [count_words(" ".join(chunk)) for chunk in scenes if chunk]
    return scene_breaks, scene_word_counts


def detect_cadence_monotony(paragraphs: list[tuple[int, str]]) -> list[int]:
    """Return starting line numbers where 6+ consecutive narrative sentences have near-identical lengths."""
    narration_sentences: list[tuple[int, int]] = []
    for lineno, para in paragraphs:
        if DIALOGUE_LINE_RE.match(para):
            continue
        stripped_quotes = QUOTED_SPEECH_RE.sub(" ", para)
        for sent in re.split(r"[.!?…]+", stripped_quotes):
            wc = count_words(sent)
            if wc >= 5:
                narration_sentences.append((lineno, wc))

    flagged_lines: list[int] = []
    idx = 0
    while idx + 6 <= len(narration_sentences):
        window = [wc for _, wc in narration_sentences[idx : idx + 6]]
        if max(window) - min(window) <= 3:
            flagged_lines.append(narration_sentences[idx][0])
            idx += 6
        else:
            idx += 1
    return flagged_lines


def _first_word_key(paragraph: str) -> str | None:
    stripped = paragraph.lstrip()
    if not stripped or stripped.startswith(("-", "—", "–", '"', "“", "‘", "'", "«", "*")):
        return None
    token = stripped.split(maxsplit=1)[0]
    cleaned = re.sub(r"[^\w]", "", token, flags=re.UNICODE).lower()
    return cleaned or None


def analyze_chapter(raw_text: str, config: ChapterConfig) -> dict:
    """Run all deterministic chapter checks and return structured telemetry + issues."""
    body_text, body_lines = strip_metadata(raw_text)
    word_count = count_words(body_text)
    paragraphs = split_paragraphs(body_lines)
    dialogue_ratio = compute_dialogue_ratio(paragraphs, word_count)
    scene_breaks, scene_word_counts = compute_scene_stats(body_lines)

    issues: list[Issue] = []

    # 1. Word count
    if word_count < config.hard_floor:
        issues.append(
            Issue(
                "FAIL",
                "length",
                None,
                f"Word count {word_count} is below hard floor ({config.hard_floor}) for profile '{config.profile}' (target {config.target_min}-{config.target_max}).",
            )
        )
    elif word_count > config.hard_ceiling:
        issues.append(
            Issue(
                "FAIL",
                "length",
                None,
                f"Word count {word_count} exceeds hard ceiling ({config.hard_ceiling}) for profile '{config.profile}'. Split at a turning beat.",
            )
        )
    elif word_count < config.target_min:
        issues.append(
            Issue(
                "WARN",
                "length",
                None,
                f"Word count {word_count} is below target minimum ({config.target_min}) for profile '{config.profile}'. Deepen an existing conflict beat.",
            )
        )
    elif word_count > config.target_max:
        issues.append(
            Issue(
                "WARN",
                "length",
                None,
                f"Word count {word_count} is above target maximum ({config.target_max}) for profile '{config.profile}'. Tighten pacing if possible.",
            )
        )

    # 2. Mid-sentence em-dash / en-dash / spaced double hyphen
    for lineno, line in body_lines:
        stripped = line.strip()
        if not stripped or SCENE_BREAK_RE.match(stripped):
            continue
        check_part = re.sub(r"^[—–-]\s*", "", stripped)
        check_part = re.sub(r"\d+\s*[–-]\s*\d+", "", check_part)
        if "—" in check_part or "–" in check_part or DOUBLE_HYPHEN_RE.search(check_part):
            issues.append(
                Issue(
                    "FAIL",
                    "dashes",
                    lineno,
                    f"Mid-sentence dash found: {stripped[:90]}",
                )
            )

    # 3. Hard convert-ese (FAIL on any match)
    for lineno, line in body_lines:
        for pattern, label in HARD_CONVERT_PATTERNS:
            if re.search(pattern, line, re.IGNORECASE):
                issues.append(
                    Issue(
                        "FAIL",
                        "convert-ese",
                        lineno,
                        f"Hard convert-ese ({label}): {line.strip()[:90]}",
                    )
                )

    # 4. Soft convert-ese (density-normalized per 1,000 words)
    per_1k = max(word_count / 1000.0, 1.0)
    soft_hits: dict[str, list[int]] = {}
    for lineno, line in body_lines:
        for pattern, label in SOFT_CONVERT_PATTERNS:
            matches = re.findall(pattern, line, re.IGNORECASE)
            if matches:
                soft_hits.setdefault(label, []).extend([lineno] * len(matches))
    for label, line_nos in soft_hits.items():
        density = len(line_nos) / per_1k
        if len(line_nos) >= 2 and density >= SOFT_CONVERT_DENSITY_PER_1K:
            issues.append(
                Issue(
                    "WARN",
                    "soft-convert",
                    min(line_nos),
                    f"Soft convert-ese '{label}' repeated {len(line_nos)}x ({density:.2f}/1k words; lines {sorted(set(line_nos))}).",
                )
            )

    # 5. Stock AI / webnovel clichés (density-normalized per 1,000 words)
    cliche_hits: list[tuple[int, str]] = []
    for lineno, line in body_lines:
        for pattern, label in CLICHE_PATTERNS:
            for _ in re.findall(pattern, line, re.IGNORECASE):
                cliche_hits.append((lineno, label))
    if cliche_hits:
        cliche_density = len(cliche_hits) / per_1k
        details = ", ".join(f"L{ln}:{lbl}" for ln, lbl in cliche_hits)
        if len(cliche_hits) >= 3 and cliche_density >= CLICHE_FAIL_DENSITY_PER_1K:
            issues.append(
                Issue(
                    "FAIL",
                    "ai-tells",
                    cliche_hits[0][0],
                    f"Too many AI/webnovel clichés ({len(cliche_hits)}x, {cliche_density:.2f}/1k words): {details}",
                )
            )
        else:
            issues.append(
                Issue(
                    "WARN",
                    "ai-tells",
                    cliche_hits[0][0],
                    f"AI/webnovel cliché detected ({len(cliche_hits)}x, {cliche_density:.2f}/1k words): {details}",
                )
            )

    # 6. Forbidden endings in the last 3 non-empty paragraphs
    for lineno, para_text in paragraphs[-3:]:
        for pattern, label in FORBIDDEN_ENDING_PATTERNS:
            if re.search(pattern, para_text, re.IGNORECASE):
                issues.append(
                    Issue(
                        "FAIL",
                        "meaningless-ending",
                        lineno,
                        f"Forbidden ending cliché ({label}): {para_text[:90]}",
                    )
                )

    # 7. Two-tier mobile paragraph length check
    heavy_mobile_lines: list[int] = []
    for lineno, para_text in paragraphs:
        p_words = count_words(para_text)
        if p_words > MAX_PARAGRAPH_WORDS:
            issues.append(
                Issue(
                    "WARN",
                    "rhythm",
                    lineno,
                    f"Long paragraph ({p_words} words > {MAX_PARAGRAPH_WORDS}); check for exposition dump.",
                )
            )
        elif p_words > MOBILE_PARAGRAPH_WORDS:
            heavy_mobile_lines.append(lineno)

    mobile_warn_threshold = max(3, int(word_count / 1000) + 1)
    if len(heavy_mobile_lines) >= mobile_warn_threshold:
        issues.append(
            Issue(
                "WARN",
                "rhythm",
                heavy_mobile_lines[0],
                f"Mobile readability: {len(heavy_mobile_lines)} paragraphs exceed {MOBILE_PARAGRAPH_WORDS} words (lines {heavy_mobile_lines[:8]}).",
            )
        )

    # 8. Anti-thủy-chữ telemetry: dialogue ratio, scene balance, cadence, repeated openers
    if word_count >= 1000:
        if dialogue_ratio < MIN_DIALOGUE_RATIO:
            issues.append(
                Issue(
                    "WARN",
                    "pacing",
                    None,
                    f"Low dialogue ratio ({dialogue_ratio * 100:.1f}% < {MIN_DIALOGUE_RATIO * 100:.0f}%); check for narration wall or thủy chữ (ignore if intentional solo survival chapter).",
                )
            )
        elif dialogue_ratio > MAX_DIALOGUE_RATIO:
            issues.append(
                Issue(
                    "WARN",
                    "pacing",
                    None,
                    f"Very high dialogue ratio ({dialogue_ratio * 100:.1f}% > {MAX_DIALOGUE_RATIO * 100:.0f}%); ground exchanges with action beats and sensory stakes.",
                )
            )

    if word_count > 3200:
        if scene_breaks < config.min_scene_breaks:
            issues.append(
                Issue(
                    "WARN",
                    "scene-balance",
                    None,
                    f"Long chapter ({word_count} words) has only {scene_breaks} '* * *' scene break(s) (recommended >= {config.min_scene_breaks} for profile '{config.profile}').",
                )
            )
        for idx, sc_words in enumerate(scene_word_counts, start=1):
            if sc_words > config.max_scene_words:
                issues.append(
                    Issue(
                        "WARN",
                        "scene-balance",
                        None,
                        f"Scene {idx} is {sc_words} words (> {config.max_scene_words}); check for mid-scene drag or missing turn.",
                    )
                )

    for cadence_line in detect_cadence_monotony(paragraphs):
        issues.append(
            Issue(
                "WARN",
                "cadence",
                cadence_line,
                "6+ consecutive narrative sentences have near-identical lengths; vary sentence rhythm.",
            )
        )

    streak_word: str | None = None
    streak_lines: list[int] = []
    for lineno, para_text in paragraphs:
        key = _first_word_key(para_text)
        if key and key == streak_word:
            streak_lines.append(lineno)
        else:
            if streak_word and len(streak_lines) >= 3:
                issues.append(
                    Issue(
                        "WARN",
                        "rhythm",
                        streak_lines[0],
                        f"{len(streak_lines)} consecutive paragraphs start with '{streak_word}' (lines {streak_lines[0]}-{streak_lines[-1]}).",
                    )
                )
            streak_word = key
            streak_lines = [lineno] if key else []
    if streak_word and len(streak_lines) >= 3:
        issues.append(
            Issue(
                "WARN",
                "rhythm",
                streak_lines[0],
                f"{len(streak_lines)} consecutive paragraphs start with '{streak_word}' (lines {streak_lines[0]}-{streak_lines[-1]}).",
            )
        )

    fail_count = sum(1 for item in issues if item.severity == "FAIL")
    warn_count = sum(1 for item in issues if item.severity == "WARN")
    status = "FAIL" if fail_count > 0 else ("PASS (with warnings)" if warn_count > 0 else "PASS")

    return {
        "status": "FAIL" if fail_count > 0 else "PASS",
        "status_detail": status,
        "profile": config.profile,
        "target_range": [config.target_min, config.target_max],
        "hard_bounds": [config.hard_floor, config.hard_ceiling],
        "word_count": word_count,
        "paragraph_count": len(paragraphs),
        "dialogue_ratio": round(dialogue_ratio, 4),
        "scene_breaks": scene_breaks,
        "scene_word_counts": scene_word_counts,
        "fail_count": fail_count,
        "warn_count": warn_count,
        "issues": [asdict(item) for item in issues],
    }


def format_report(result: dict, path: Path) -> str:
    scene_info = (
        f"Scenes: {len(result['scene_word_counts'])} ({', '.join(str(x) for x in result['scene_word_counts'])}w)"
        if result["scene_word_counts"]
        else "Scenes: 0"
    )
    lines = [
        f"=== Chapter Check: {path} ===",
        (
            f"Profile: {result['profile']} | Words: {result['word_count']} "
            f"(target {result['target_range'][0]}-{result['target_range'][1]}, "
            f"bounds {result['hard_bounds'][0]}-{result['hard_bounds'][1]})"
        ),
        (
            f"Paragraphs: {result['paragraph_count']} | Dialogue: {result['dialogue_ratio'] * 100:.1f}% | "
            f"{scene_info} | FAIL: {result['fail_count']} | WARN: {result['warn_count']}"
        ),
    ]
    fails = [i for i in result["issues"] if i["severity"] == "FAIL"]
    warns = [i for i in result["issues"] if i["severity"] == "WARN"]
    if fails:
        lines.append(f"\nFAIL ({len(fails)}):")
        for item in fails:
            loc = f"L{item['line']}" if item["line"] is not None else "GLOBAL"
            lines.append(f"  - [{item['category']}, {loc}] {item['message']}")
    if warns:
        lines.append(f"\nWARN ({len(warns)}):")
        for item in warns:
            loc = f"L{item['line']}" if item["line"] is not None else "GLOBAL"
            lines.append(f"  - [{item['category']}, {loc}] {item['message']}")
    lines.append(f"\nSTATUS: {result['status_detail']}")
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Check a Vietnamese Chinese-style novel chapter for length, convert-ese, AI clichés, meaningless endings, and anti-thủy-chữ pacing."
    )
    parser.add_argument("chapter_path", type=Path, help="Path to the chapter markdown file.")
    parser.add_argument(
        "--profile",
        choices=sorted(PROFILES.keys()),
        default=None,
        help="Length profile (default: novel.config.json or 'dai-chuong' 3,500-5,000 words).",
    )
    parser.add_argument("--config", type=Path, default=None, help="Explicit path to novel.config.json.")
    parser.add_argument("--min-words", type=int, default=None, help="Override target minimum word count.")
    parser.add_argument("--max-words", type=int, default=None, help="Override target maximum word count.")
    parser.add_argument("--soft-min", type=int, default=None, help="Override hard floor before FAIL.")
    parser.add_argument("--soft-max", type=int, default=None, help="Override hard ceiling before FAIL.")
    parser.add_argument("--json", action="store_true", help="Output structured JSON report.")
    return parser


def main(argv: Iterable[str] | None = None) -> int:
    configure_utf8_stdout()
    args = build_parser().parse_args(list(argv) if argv is not None else None)
    if not args.chapter_path.is_file():
        print(f"FAIL: File not found: {args.chapter_path}", file=sys.stderr)
        return 2

    try:
        config = load_chapter_config(
            anchor=args.chapter_path,
            config_path=args.config,
            profile=args.profile,
            min_words=args.min_words,
            max_words=args.max_words,
            soft_min=args.soft_min,
            soft_max=args.soft_max,
        )
    except (ValueError, json.JSONDecodeError) as exc:
        print(f"FAIL: Invalid configuration: {exc}", file=sys.stderr)
        return 2

    raw_text = args.chapter_path.read_text(encoding="utf-8")
    result = analyze_chapter(raw_text, config)
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(format_report(result, args.chapter_path))
    return 0 if result["fail_count"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
