#!/usr/bin/env python3
"""Mechanical & anti-thủy-chữ checker + shared profile config for chinese-novel-writer."""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Iterable

DEFAULT_PROFILE = "dai-chuong"

PROFILES: dict[str, dict[str, Any]] = {
    "standard": {
        "label": "Chuẩn webnovel (2.000-3.000 chữ)",
        "target_min": 2000,
        "target_max": 3000,
        "hard_floor": 1900,
        "hard_ceiling": 3200,
        "scenes": "2-3",
        "scene_budget": "800-1,000",
        "min_scene_breaks": 1,
        "max_scene_words": 1700,
        "draft_passes": 1,
    },
    "dai-chuong": {
        "label": "Đại chương (3.500-5.000 chữ)",
        "target_min": 3500,
        "target_max": 5000,
        "hard_floor": 3200,
        "hard_ceiling": 5500,
        "scenes": "4-5",
        "scene_budget": "850-1,100",
        "min_scene_breaks": 2,
        "max_scene_words": 2000,
        "draft_passes": 2,
    },
    "sieu-dai": {
        "label": "Siêu đại chương (5.000-6.500 chữ)",
        "target_min": 5000,
        "target_max": 6500,
        "hard_floor": 4600,
        "hard_ceiling": 7200,
        "scenes": "5-6",
        "scene_budget": "900-1,200",
        "min_scene_breaks": 3,
        "max_scene_words": 2200,
        "draft_passes": 2,
    },
}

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
    (r"(?<!\w)hít\s+(?:một\s+hơi\s+thật\s+sâu|vào\s+một\s+ngụm\s+khí\s+lạnh)(?!\w)", "hít hơi sâu/khí lạnh"),
    (r"(?<!\w)luồng\s+điện\s+chạy\s+dọc\s+sống\s+lưng(?!\w)", "luồng điện sống lưng"),
    (r"(?<!\w)đồng\s+tử\s+(?:co\s+rút|chợt\s+co)(?!\w)", "đồng tử co rút"),
    (r"(?<!\w)khóe\s+(?:môi|miệng)\s+(?:nhếch|cong)\s+lên(?!\w)", "khóe môi nhếch lên"),
    (r"(?<!\w)siết\s+chặt\s+nắm\s+tay(?!\w)", "siết chặt nắm tay"),
    (r"(?<!\w)tim\s+đập\s+lỡ\s+một\s+nhịp(?!\w)", "tim đập lỡ nhịp"),
    (r"(?<!\w)toàn\s+thân\s+run\s+lên\s+bần\s+bật(?!\w)", "toàn thân run bần bật"),
    (r"(?<!\w)ánh\s+mắt\s+(?:sắc\s+như\s+dao|lóe\s+lên\s+tia)(?!\w)", "ánh mắt sắc/lóe tia"),
    (r"(?<!\w)(?:trong\s+)?ánh\s+mắt\s+(?:đầy\s+)?kinh\s+hãi(?!\w)", "ánh mắt kinh hãi"),
    (r"(?<!\w)(?:mí\s+mắt\s+giật\s+liên\s+hồi|khóe\s+mắt\s+giật\s+giật)(?!\w)", "mí/khóe mắt giật"),
    (r"(?<!\w)thở\s+ra\s+một\s+hơi\s+nặng\s+nề(?!\w)", "thở ra hơi nặng nề"),
    (r"(?<!\w)không\s+khí\s+như\s+đông\s+cứng(?!\w)", "không khí đông cứng"),
    (r"(?<!\w)không\s+phải\s+[^\n.!?]{1,70}\s+mà\s+là(?!\w)", "không phải X mà là Y"),
    (r"(?<!\w)không\s+chỉ\s+[^\n.!?]{1,70}\s+mà\s+còn(?!\w)", "không chỉ X mà còn Y"),
    (r"(?<!\w)đây\s+không\s+phải\s+[^\n.!?]{1,60}\s+đây\s+là(?!\w)", "đây không phải X đây là Y"),
    (r"(?<!\w)suy\s+cho\s+cùng(?!\w)", "suy cho cùng"),
)

FORBIDDEN_ENDING_PATTERNS: tuple[tuple[str, str], ...] = (
    (r"bánh\s+xe\s+vận\s+mệnh", "bánh xe vận mệnh"),
    (r"mọi\s+(?:chuyện|thứ)\s+chỉ\s+mới\s+bắt\s+đầu", "mọi thứ chỉ mới bắt đầu"),
    (r"chỉ\s+(?:mới\s+)?là\s+khởi\s+đầu", "chỉ mới là khởi đầu"),
    (r"câu\s+chuyện\s+thực\s+sự\s+mới\s+bắt\s+đầu", "câu chuyện mới bắt đầu"),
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


@dataclass(frozen=True)
class ChapterConfig:
    profile: str
    label: str
    target_min: int
    target_max: int
    hard_floor: int
    hard_ceiling: int
    scenes: str
    scene_budget: str
    min_scene_breaks: int
    max_scene_words: int
    draft_passes: int
    title: str = ""
    author: str = ""
    config_source: str = "default"


@dataclass
class Issue:
    severity: str
    category: str
    line: int | None
    message: str


def configure_utf8_stdout() -> None:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8", errors="replace")
            except Exception:
                pass


def find_config_path(anchor: Path | None) -> Path | None:
    if anchor is None:
        return None
    resolved = anchor.resolve()
    cands = [resolved / "novel.config.json"] if resolved.is_dir() else [resolved.parent / "novel.config.json", resolved.parent.parent / "novel.config.json"]
    for c in cands:
        if c.is_file():
            return c
    return None


def load_chapter_config(
    *,
    anchor: Path | None = None,
    config_path: Path | None = None,
    profile: str | None = None,
    min_words: int | None = None,
    max_words: int | None = None,
    soft_min: int | None = None,
    soft_max: int | None = None,
) -> ChapterConfig:
    raw: dict[str, Any] = {}
    cfg_file = config_path if config_path is not None else find_config_path(anchor)
    source = "default"
    if cfg_file is not None and cfg_file.is_file():
        raw = json.loads(cfg_file.read_text(encoding="utf-8"))
        source = str(cfg_file)

    chosen = profile or raw.get("profile") or DEFAULT_PROFILE
    if chosen not in PROFILES:
        raise ValueError(f"Unknown profile '{chosen}'. Valid: {', '.join(sorted(PROFILES))}")
    base = PROFILES[chosen]

    def _pick(cli_val: int | None, key: str) -> int:
        if cli_val is not None:
            return cli_val
        return int(raw[key]) if raw.get(key) is not None else int(base[key])

    t_min, t_max = _pick(min_words, "target_min"), _pick(max_words, "target_max")
    h_floor, h_ceil = _pick(soft_min, "hard_floor"), _pick(soft_max, "hard_ceiling")
    if min_words is not None and soft_min is None and h_floor > t_min:
        h_floor = max(100, int(t_min * 0.92))
    if max_words is not None and soft_max is None and h_ceil < t_max:
        h_ceil = int(t_max * 1.1)

    return ChapterConfig(
        profile=chosen,
        label=str(raw.get("label") or base["label"]),
        target_min=t_min,
        target_max=t_max,
        hard_floor=h_floor,
        hard_ceiling=h_ceil,
        scenes=str(raw.get("scenes") or base["scenes"]),
        scene_budget=str(raw.get("scene_budget") or base["scene_budget"]),
        min_scene_breaks=_pick(None, "min_scene_breaks"),
        max_scene_words=_pick(None, "max_scene_words"),
        draft_passes=int(raw.get("draft_passes") or base["draft_passes"]),
        title=str(raw.get("title") or ""),
        author=str(raw.get("author") or ""),
        config_source=source,
    )


def strip_metadata(text: str) -> tuple[str, list[tuple[int, str]]]:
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
    stop_pat = re.compile(r"^(?:\*{0,2}(?:Trạng\s+thái\s+cuối\s+chương|Save\s+Card)|#{1,4}\s*(?:Cập\s+nhật\s+.*continuity|Save\s+Card))", re.IGNORECASE)

    for idx in range(start_idx, len(lines)):
        cur = lines[idx]
        while True:
            if in_comment:
                end = cur.find("-->")
                if end == -1:
                    cur = ""
                    break
                cur = cur[end + 3 :]
                in_comment = False
            else:
                st = cur.find("<!--")
                if st == -1:
                    break
                end = cur.find("-->", st + 4)
                if end == -1:
                    cur = cur[:st]
                    in_comment = True
                    break
                cur = cur[:st] + cur[end + 3 :]

        stripped = cur.strip()
        if stop_pat.match(stripped):
            while body_lines and not body_lines[-1][1].strip():
                body_lines.pop()
            if body_lines and body_lines[-1][1].strip() == "---":
                body_lines.pop()
            break
        if not skipped_title and stripped:
            skipped_title = True
            if stripped.startswith("#"):
                continue
        body_lines.append((idx + 1, cur))

    return "\n".join(line for _, line in body_lines), body_lines


def count_words(text: str) -> int:
    return len(WORD_RE.findall(text))


def split_paragraphs(body_lines: list[tuple[int, str]]) -> list[tuple[int, str]]:
    paragraphs: list[tuple[int, str]] = []
    buf: list[str] = []
    start: int | None = None
    for lineno, line in body_lines:
        s = line.strip()
        if not s or SCENE_BREAK_RE.match(s):
            if buf and start is not None:
                paragraphs.append((start, " ".join(buf)))
                buf, start = [], None
            continue
        if start is None:
            start = lineno
        buf.append(s)
    if buf and start is not None:
        paragraphs.append((start, " ".join(buf)))
    return paragraphs


def compute_dialogue_ratio(paragraphs: list[tuple[int, str]], total_words: int) -> float:
    if total_words <= 0:
        return 0.0
    dlg_words = 0
    for _, para in paragraphs:
        if DIALOGUE_LINE_RE.match(para):
            dlg_words += count_words(para)
        else:
            for m in QUOTED_SPEECH_RE.finditer(para):
                dlg_words += count_words(m.group(1))
    return min(1.0, dlg_words / total_words)


def compute_scene_stats(body_lines: list[tuple[int, str]]) -> tuple[int, list[int]]:
    breaks = 0
    scenes: list[list[str]] = [[]]
    for _, line in body_lines:
        s = line.strip()
        if SCENE_BREAK_RE.match(s):
            if scenes[-1]:
                breaks += 1
                scenes.append([])
        elif s:
            scenes[-1].append(s)
    return breaks, [count_words(" ".join(chunk)) for chunk in scenes if chunk]


def detect_cadence_monotony(paragraphs: list[tuple[int, str]]) -> list[int]:
    sents: list[tuple[int, int]] = []
    for lineno, para in paragraphs:
        if DIALOGUE_LINE_RE.match(para):
            continue
        for sent in re.split(r"[.!?…]+", QUOTED_SPEECH_RE.sub(" ", para)):
            wc = count_words(sent)
            if wc >= 5:
                sents.append((lineno, wc))
    flagged: list[int] = []
    i = 0
    while i + 6 <= len(sents):
        win = [wc for _, wc in sents[i : i + 6]]
        if max(win) - min(win) <= 3:
            flagged.append(sents[i][0])
            i += 6
        else:
            i += 1
    return flagged


def _first_word_key(paragraph: str) -> str | None:
    s = paragraph.lstrip()
    if not s or s.startswith(("-", "—", "–", '"', "“", "‘", "'", "«", "*")):
        return None
    cleaned = re.sub(r"[^\w]", "", s.split(maxsplit=1)[0], flags=re.UNICODE).lower()
    return cleaned or None


def analyze_chapter(raw_text: str, config: ChapterConfig) -> dict[str, Any]:
    body_text, body_lines = strip_metadata(raw_text)
    wc = count_words(body_text)
    paragraphs = split_paragraphs(body_lines)
    dlg_ratio = compute_dialogue_ratio(paragraphs, wc)
    scene_breaks, scene_words = compute_scene_stats(body_lines)
    issues: list[Issue] = []

    # 1. Word count
    if wc < config.hard_floor:
        issues.append(Issue("FAIL", "length", None, f"{wc}w < floor {config.hard_floor} ({config.profile} target {config.target_min}-{config.target_max})."))
    elif wc > config.hard_ceiling:
        issues.append(Issue("FAIL", "length", None, f"{wc}w > ceiling {config.hard_ceiling} ({config.profile}); split at turning beat."))
    elif wc < config.target_min:
        issues.append(Issue("WARN", "length", None, f"{wc}w < target {config.target_min} ({config.profile})."))
    elif wc > config.target_max:
        issues.append(Issue("WARN", "length", None, f"{wc}w > target {config.target_max} ({config.profile})."))

    # 2. Mid-sentence dashes (allow dialogue opener & numeric ranges 20–30)
    for ln, line in body_lines:
        s = line.strip()
        if not s or SCENE_BREAK_RE.match(s):
            continue
        chk = re.sub(r"\d+\s*[–-]\s*\d+", "", re.sub(r"^[—–-]\s*", "", s))
        if "—" in chk or "–" in chk or DOUBLE_HYPHEN_RE.search(chk):
            issues.append(Issue("FAIL", "dashes", ln, f"Mid-sentence dash: {s[:80]}"))

    # 3. Hard convert-ese
    for ln, line in body_lines:
        for pat, lbl in HARD_CONVERT_PATTERNS:
            if re.search(pat, line, re.IGNORECASE):
                issues.append(Issue("FAIL", "convert-ese", ln, f"Hard convert-ese ({lbl}): {line.strip()[:80]}"))

    # 4. Soft convert-ese (density per 1,000 words)
    per_1k = max(wc / 1000.0, 1.0)
    soft_hits: dict[str, list[int]] = {}
    for ln, line in body_lines:
        for pat, lbl in SOFT_CONVERT_PATTERNS:
            hits = re.findall(pat, line, re.IGNORECASE)
            if hits:
                soft_hits.setdefault(lbl, []).extend([ln] * len(hits))
    for lbl, lns in soft_hits.items():
        dens = len(lns) / per_1k
        if len(lns) >= 2 and dens >= SOFT_CONVERT_DENSITY_PER_1K:
            issues.append(Issue("WARN", "soft-convert", min(lns), f"'{lbl}' {len(lns)}x ({dens:.2f}/1k; L{sorted(set(lns))})."))

    # 5. Clichés (density per 1,000 words)
    cliches: list[tuple[int, str]] = []
    for ln, line in body_lines:
        for pat, lbl in CLICHE_PATTERNS:
            for _ in re.findall(pat, line, re.IGNORECASE):
                cliches.append((ln, lbl))
    if cliches:
        dens = len(cliches) / per_1k
        sev = "FAIL" if len(cliches) >= 3 and dens >= CLICHE_FAIL_DENSITY_PER_1K else "WARN"
        detail = ", ".join(f"L{ln}:{lbl}" for ln, lbl in cliches[:6])
        issues.append(Issue(sev, "ai-tells", cliches[0][0], f"Clichés {len(cliches)}x ({dens:.2f}/1k): {detail}"))

    # 6. Forbidden endings in last 3 paragraphs
    for ln, ptxt in paragraphs[-3:]:
        for pat, lbl in FORBIDDEN_ENDING_PATTERNS:
            if re.search(pat, ptxt, re.IGNORECASE):
                issues.append(Issue("FAIL", "meaningless-ending", ln, f"Forbidden ending ({lbl}): {ptxt[:80]}"))

    # 7. Mobile paragraph length & dumps
    heavy_mobile: list[int] = []
    for ln, ptxt in paragraphs:
        pw = count_words(ptxt)
        if pw > MAX_PARAGRAPH_WORDS:
            issues.append(Issue("WARN", "rhythm", ln, f"Long paragraph {pw}w > {MAX_PARAGRAPH_WORDS} (dump risk)."))
        elif pw > MOBILE_PARAGRAPH_WORDS:
            heavy_mobile.append(ln)
    if len(heavy_mobile) >= max(3, int(wc / 1000) + 1):
        issues.append(Issue("WARN", "rhythm", heavy_mobile[0], f"{len(heavy_mobile)} paragraphs > {MOBILE_PARAGRAPH_WORDS}w (L{heavy_mobile[:6]})."))

    # 8. Anti-thủy-chữ telemetry: dialogue ratio, scene balance, cadence, repeated openers
    if wc >= 1000:
        if dlg_ratio < MIN_DIALOGUE_RATIO:
            issues.append(Issue("WARN", "pacing", None, f"Low dialogue {dlg_ratio*100:.1f}% < 15% (narration wall risk)."))
        elif dlg_ratio > MAX_DIALOGUE_RATIO:
            issues.append(Issue("WARN", "pacing", None, f"High dialogue {dlg_ratio*100:.1f}% > 72% (add action beats)."))

    if wc > 3200:
        if scene_breaks < config.min_scene_breaks:
            issues.append(Issue("WARN", "scene-balance", None, f"Only {scene_breaks} '* * *' break(s) for {wc}w (need >= {config.min_scene_breaks})."))
        for idx, sw in enumerate(scene_words, 1):
            if sw > config.max_scene_words:
                issues.append(Issue("WARN", "scene-balance", None, f"Scene {idx} = {sw}w > {config.max_scene_words}w."))

    for cln in detect_cadence_monotony(paragraphs):
        issues.append(Issue("WARN", "cadence", cln, "6+ consecutive narrative sentences share near-identical length."))

    streak_w: str | None = None
    streak_l: list[int] = []
    for ln, ptxt in paragraphs:
        k = _first_word_key(ptxt)
        if k and k == streak_w:
            streak_l.append(ln)
        else:
            if streak_w and len(streak_l) >= 3:
                issues.append(Issue("WARN", "rhythm", streak_l[0], f"{len(streak_l)} paragraphs start with '{streak_w}' (L{streak_l[0]}-L{streak_l[-1]})."))
            streak_w, streak_l = k, ([ln] if k else [])
    if streak_w and len(streak_l) >= 3:
        issues.append(Issue("WARN", "rhythm", streak_l[0], f"{len(streak_l)} paragraphs start with '{streak_w}' (L{streak_l[0]}-L{streak_l[-1]})."))

    fails = sum(1 for i in issues if i.severity == "FAIL")
    warns = sum(1 for i in issues if i.severity == "WARN")
    return {
        "status": "FAIL" if fails else "PASS",
        "status_detail": "FAIL" if fails else ("PASS (with warnings)" if warns else "PASS"),
        "profile": config.profile,
        "target_range": [config.target_min, config.target_max],
        "hard_bounds": [config.hard_floor, config.hard_ceiling],
        "word_count": wc,
        "paragraph_count": len(paragraphs),
        "dialogue_ratio": round(dlg_ratio, 4),
        "scene_breaks": scene_breaks,
        "scene_word_counts": scene_words,
        "fail_count": fails,
        "warn_count": warns,
        "issues": [asdict(i) for i in issues],
    }


def format_report(result: dict[str, Any], path: Path, verbose: bool = False) -> str:
    summary = (
        f"{result['status']} | {path.name} | {result['word_count']:,}w ({result['profile']}) | "
        f"dlg {result['dialogue_ratio']*100:.1f}% | {len(result['scene_word_counts'])} scenes | "
        f"{result['fail_count']} FAIL / {result['warn_count']} WARN"
    )
    if not verbose and result["fail_count"] == 0 and result["warn_count"] == 0:
        return summary

    lines = [summary]
    if verbose:
        lines.append(
            f"Target: {result['target_range'][0]}-{result['target_range'][1]}w (bounds {result['hard_bounds'][0]}-{result['hard_bounds'][1]}w) | "
            f"Paragraphs: {result['paragraph_count']} | Scene split: {result['scene_word_counts']}"
        )
    for item in result["issues"]:
        loc = f"L{item['line']}" if item["line"] is not None else "GLOBAL"
        lines.append(f"  [{item['severity']}] ({item['category']}, {loc}) {item['message']}")
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Check chapter length, convert-ese, clichés, endings, and anti-thủy-chữ pacing.")
    p.add_argument("chapter_path", type=Path, help="Chapter markdown file.")
    p.add_argument("--profile", choices=sorted(PROFILES.keys()), default=None, help="Length profile (default: novel.config.json or dai-chuong).")
    p.add_argument("--config", type=Path, default=None, help="Explicit novel.config.json path.")
    p.add_argument("--min-words", type=int, default=None)
    p.add_argument("--max-words", type=int, default=None)
    p.add_argument("--soft-min", type=int, default=None)
    p.add_argument("--soft-max", type=int, default=None)
    p.add_argument("--verbose", action="store_true", help="Always print detailed metrics.")
    p.add_argument("--json", action="store_true", help="Output JSON.")
    return p


def main(argv: Iterable[str] | None = None) -> int:
    configure_utf8_stdout()
    args = build_parser().parse_args(list(argv) if argv is not None else None)
    if not args.chapter_path.is_file():
        print(f"FAIL: File not found: {args.chapter_path}", file=sys.stderr)
        return 2
    try:
        cfg = load_chapter_config(
            anchor=args.chapter_path,
            config_path=args.config,
            profile=args.profile,
            min_words=args.min_words,
            max_words=args.max_words,
            soft_min=args.soft_min,
            soft_max=args.soft_max,
        )
    except (ValueError, json.JSONDecodeError) as exc:
        print(f"FAIL: Invalid config: {exc}", file=sys.stderr)
        return 2

    res = analyze_chapter(args.chapter_path.read_text(encoding="utf-8"), cfg)
    print(json.dumps(res, ensure_ascii=False, indent=2) if args.json else format_report(res, args.chapter_path, verbose=args.verbose))
    return 0 if res["fail_count"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
