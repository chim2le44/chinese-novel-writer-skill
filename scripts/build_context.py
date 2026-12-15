#!/usr/bin/env python3
"""Zero-ceremony context compiler for chinese-novel-writer projects.

Assembles one token-budgeted Markdown briefing packet before drafting Chapter N:
1. Active length profile & scene budget (from novel.config.json or default 'dai-chuong').
2. World rules & live MC sheet (or story-bible.md fallback).
3. ONLY the 'Đang hoạt động' section of bible/characters.md (excludes inactive/dead).
4. Priority foreshadowing nudges (current Arc or open >= 20 chapters).
5. Current continuity state & closed-arc summaries.
6. Exact beat sheet for Chapter N from the active arc file (or outline.md).
7. Last N non-empty lines of Chapter N-1 for seamless opening handoff.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from typing import Iterable

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from check_chapter import strip_metadata  # noqa: E402
from config_loader import PROFILES, configure_utf8_stdout, load_chapter_config  # noqa: E402

FORESHADOW_NUDGE_AGE = 20


def parse_chapter_number(path: Path) -> int | None:
    m = re.search(r"chuong[-_]?(\d+)\.md$", path.name, re.IGNORECASE)
    return int(m.group(1)) if m else None


def find_chapters(chapters_dir: Path) -> list[tuple[int, Path]]:
    if not chapters_dir.is_dir():
        return []
    found: list[tuple[int, Path]] = []
    for p in sorted(chapters_dir.glob("*.md")):
        num = parse_chapter_number(p)
        if num is not None:
            found.append((num, p))
    found.sort(key=lambda item: item[0])
    return found


def extract_markdown_section(text: str, heading_pattern: str, level: int = 2) -> str:
    """Extract a markdown section matching heading_pattern until the next same-or-higher heading."""
    lines = text.splitlines()
    prefix = "#" * level
    start_pat = re.compile(rf"^{re.escape(prefix)}\s+{heading_pattern}", re.IGNORECASE)
    stop_pat = re.compile(rf"^#{{1,{level}}}\s+\S")

    captured: list[str] = []
    inside = False
    for line in lines:
        if not inside:
            if start_pat.match(line.strip()):
                inside = True
                captured.append(line)
        else:
            if stop_pat.match(line.strip()):
                break
            captured.append(line)
    return "\n".join(captured).strip()


def extract_active_characters(characters_path: Path) -> str:
    if not characters_path.is_file():
        return ""
    raw = characters_path.read_text(encoding="utf-8")
    active = extract_markdown_section(raw, r"Đang\s+hoạt\s+động", level=2)
    return active if active else raw.strip()


def extract_priority_foreshadowing(
    continuity_text: str,
    target_chapter: int,
    active_arc_label: str,
) -> list[str]:
    """Return open foreshadowing rows belonging to the active arc or aged >= FORESHADOW_NUDGE_AGE."""
    nudges: list[str] = []
    arc_num_match = re.search(r"(\d+)", active_arc_label)
    active_arc_num = int(arc_num_match.group(1)) if arc_num_match else None

    for line in continuity_text.splitlines():
        stripped = line.strip()
        if not stripped.startswith("|") or re.match(r"^\|\s*-+", stripped):
            continue
        cells = [c.strip() for c in stripped.strip("|").split("|")]
        if len(cells) < 5:
            continue
        pb_id, planted_col, detail, arc_col, status = cells[:5]
        note = cells[5] if len(cells) >= 6 else ""
        if not re.search(r"đang\s+(?:mở|treo)", status, re.IGNORECASE):
            continue

        planted_m = re.search(r"(\d+)", planted_col)
        planted_ch = int(planted_m.group(1)) if planted_m else 0
        age = max(0, target_chapter - planted_ch) if planted_ch > 0 else 0

        arc_match = False
        if active_arc_num is not None:
            row_arc_m = re.search(r"(\d+)", arc_col)
            if row_arc_m and int(row_arc_m.group(1)) == active_arc_num:
                arc_match = True

        if arc_match or age >= FORESHADOW_NUDGE_AGE:
            reason = f"tuổi {age} chương" if age >= FORESHADOW_NUDGE_AGE else f"thuộc {arc_col}"
            suffix = f" ({note})" if note else ""
            nudges.append(f"- **{pb_id}** [Gieo Ch. {planted_ch} | {reason}]: {detail}{suffix}")
    return nudges


def find_arc_beat(project_dir: Path, target_chapter: int) -> tuple[str, str, str]:
    """Return (arc_label, arc_header, chapter_beat_block) for target_chapter."""
    candidates: list[Path] = []
    arcs_dir = project_dir / "arcs"
    if arcs_dir.is_dir():
        def _arc_sort_key(p: Path) -> tuple[int, str]:
            m = re.search(r"(\d+)", p.stem)
            return (int(m.group(1)) if m else 9999, p.name)
        candidates.extend(sorted(arcs_dir.glob("*.md"), key=_arc_sort_key))

    outline_file = project_dir / "outline.md"
    if outline_file.is_file():
        candidates.append(outline_file)

    ch_pat = re.compile(rf"^\s*[-*]\s*\*\*Chương\s+0*{target_chapter}\b", re.IGNORECASE)
    next_ch_pat = re.compile(r"^\s*[-*]\s*\*\*Chương\s+\d+\b|^#{1,3}\s+\S", re.IGNORECASE)

    fallback_file: Path | None = None
    for path in candidates:
        text = path.read_text(encoding="utf-8")
        lines = text.splitlines()
        fallback_file = path
        for idx, line in enumerate(lines):
            if ch_pat.match(line):
                beat_lines = [line]
                for sub in lines[idx + 1 :]:
                    if next_ch_pat.match(sub):
                        break
                    beat_lines.append(sub)
                # Extract arc header lines before "## Danh sách chương" / "### Kế hoạch"
                header_lines: list[str] = []
                for hline in lines:
                    if re.match(r"^#{2,3}\s+(?:Danh\s+sách\s+chương|Kế\s+hoạch)", hline.strip(), re.IGNORECASE):
                        break
                    header_lines.append(hline)
                arc_label = path.stem
                return arc_label, "\n".join(header_lines).strip(), "\n".join(beat_lines).strip()

    if fallback_file is not None:
        return fallback_file.stem, fallback_file.read_text(encoding="utf-8").strip()[:1200], ""
    return "", "", ""


def extract_previous_tail(chapters: list[tuple[int, Path]], target_chapter: int, tail_lines: int) -> tuple[int | None, str]:
    prev_num = target_chapter - 1
    if prev_num < 1:
        return None, ""
    prev_path = None
    for num, path in chapters:
        if num == prev_num:
            prev_path = path
            break
    if prev_path is None:
        return None, ""
    raw = prev_path.read_text(encoding="utf-8")
    body_text, _ = strip_metadata(raw)
    non_empty = [ln.strip() for ln in body_text.splitlines() if ln.strip()]
    tail = non_empty[-tail_lines:] if len(non_empty) > tail_lines else non_empty
    return prev_num, "\n\n".join(tail)


def build_context(project_dir: Path, chapter: int | None = None, tail_lines: int = 25, profile: str | None = None) -> str:
    if not project_dir.is_dir():
        raise FileNotFoundError(f"Project directory not found: {project_dir}")

    cfg = load_chapter_config(anchor=project_dir, profile=profile)
    chapters = find_chapters(project_dir / "chapters")
    latest_ch = chapters[-1][0] if chapters else 0
    target_ch = chapter if chapter is not None else (latest_ch + 1)

    sections: list[str] = [
        f"# Chapter Briefing Packet: Chương {target_ch:03d}",
        "",
        "## 1. Hợp đồng độ dài & Nhịp chương",
        f"- **Hồ sơ độ dài:** `{cfg.profile}` — {cfg.label} (mục tiêu `{cfg.target_min}–{cfg.target_max}` chữ, biên cứng `{cfg.hard_floor}–{cfg.hard_ceiling}` chữ)",
        f"- **Số cảnh & Ngân sách:** {cfg.scenes} cảnh (~{cfg.scene_budget} chữ/cảnh), tối thiểu `{cfg.min_scene_breaks}` dấu ngắt `* * *`, mỗi cảnh không quá `{cfg.max_scene_words}` chữ.",
        f"- **Số lượt viết khuyến nghị:** {cfg.draft_passes} lượt ({'tách 2 nửa Cảnh 1-2 rồi Cảnh 3-5, sau đó nối mạch' if cfg.draft_passes >= 2 else '1 lượt gọn theo 2-3 cảnh'}).",
    ]

    # Arc beat & priority foreshadowing
    arc_label, arc_header, chapter_beat = find_arc_beat(project_dir, target_ch)

    continuity_path = project_dir / "continuity.md"
    continuity_text = continuity_path.read_text(encoding="utf-8").strip() if continuity_path.is_file() else ""
    if continuity_text:
        nudges = extract_priority_foreshadowing(continuity_text, target_ch, arc_label)
        if nudges:
            sections.extend(["", "## 2. Phục bút ưu tiên (Cần chạm hoặc thu hoạch)", *nudges])

    # Chapter beat from active arc
    if chapter_beat or arc_header:
        sections.extend(["", f"## 3. Dàn ý Chương {target_ch:03d} ({arc_label or 'outline'})"])
        if arc_header:
            sections.append(arc_header)
        if chapter_beat:
            sections.extend(["", "### Beat mục tiêu của chương này", chapter_beat])
        else:
            sections.append(f"*(Chưa có mục Chương {target_ch:03d} trong dàn ý; khóa 4-5 cảnh nhân quả trước khi viết.)*")

    # Continuity state
    if continuity_text:
        sections.extend(["", "## 4. Trạng thái hiện tại (`continuity.md`)", continuity_text])

    # Selective Bible loading
    bible_dir = project_dir / "bible"
    world_rules = bible_dir / "world-rules.md"
    mc_sheet = bible_dir / "mc-sheet.md"
    characters_file = bible_dir / "characters.md"
    legacy_bible = project_dir / "story-bible.md"

    if world_rules.is_file() or mc_sheet.is_file() or characters_file.is_file():
        if world_rules.is_file():
            sections.extend(["", "## 5. Quy tắc thế giới (`bible/world-rules.md`)", world_rules.read_text(encoding="utf-8").strip()])
        if mc_sheet.is_file():
            sections.extend(["", "## 6. Sổ nhân vật chính (`bible/mc-sheet.md`)", mc_sheet.read_text(encoding="utf-8").strip()])
        if characters_file.is_file():
            active_chars = extract_active_characters(characters_file)
            if active_chars:
                sections.extend(["", "## 7. Nhân vật đang hoạt động (`bible/characters.md` — đã lọc bỏ nhân vật vắng/chết)", active_chars])
    elif legacy_bible.is_file():
        sections.extend(["", "## 5. Story Bible (`story-bible.md`)", legacy_bible.read_text(encoding="utf-8").strip()])

    # Previous chapter tail
    prev_num, prev_tail = extract_previous_tail(chapters, target_ch, tail_lines)
    if prev_num is not None and prev_tail:
        sections.extend(["", f"## 8. Đoạn kết Chương {prev_num:03d} ({tail_lines} đoạn cuối để nối mạch)", prev_tail])

    return "\n".join(sections).strip() + "\n"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Compile a lean, token-budgeted context briefing packet before drafting Chapter N."
    )
    parser.add_argument("project_dir", type=Path, help="Path to the novel project directory.")
    parser.add_argument("--chapter", type=int, default=None, help="Target chapter number (default: latest + 1).")
    parser.add_argument("--tail-lines", type=int, default=25, help="Number of trailing paragraphs/lines from previous chapter (default: 25).")
    parser.add_argument("--profile", choices=sorted(PROFILES.keys()), default=None, help="Override length profile.")
    parser.add_argument("--out", type=Path, default=None, help="Optional file path to write the briefing packet instead of stdout.")
    return parser


def main(argv: Iterable[str] | None = None) -> int:
    configure_utf8_stdout()
    args = build_parser().parse_args(list(argv) if argv is not None else None)
    try:
        packet = build_context(
            args.project_dir,
            chapter=args.chapter,
            tail_lines=args.tail_lines,
            profile=args.profile,
        )
    except (FileNotFoundError, ValueError) as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        return 1

    if args.out is not None:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(packet, encoding="utf-8")
        print(f"Wrote context briefing packet to {args.out}")
    else:
        print(packet)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
