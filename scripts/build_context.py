#!/usr/bin/env python3
"""Lightweight context saver & briefing compiler for Gemini Web and local agents.

Modes:
- --save-snapshot : Compress project state into context-snapshot.md (hard cap <= 700 words).
- --mode delta    : Same-thread continuation (~200-400 words): Chapter N beat, priority
                    foreshadowing nudges, and only state lines changed since snapshot.
- --mode resume   : Fresh thread / scheduled run (default, hard cap <= 1,100 words):
                    context-snapshot.md + Chapter N beat + last 6-8 lines of Chapter N-1.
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

from check_chapter import (  # noqa: E402
    PROFILES,
    configure_utf8_stdout,
    count_words,
    load_chapter_config,
    strip_metadata,
)

SNAPSHOT_WORD_CAP = 700
RESUME_WORD_CAP = 1100
FORESHADOW_NUDGE_AGE = 20
SNAPSHOT_FILENAME = "context-snapshot.md"


def parse_chapter_number(path: Path) -> int | None:
    m = re.search(r"chuong[-_]?(\d+)\.md$", path.name, re.IGNORECASE)
    return int(m.group(1)) if m else None


def find_chapters(chapters_dir: Path) -> list[tuple[int, Path]]:
    if not chapters_dir.is_dir():
        return []
    found = [(num, p) for p in sorted(chapters_dir.glob("*.md")) if (num := parse_chapter_number(p)) is not None]
    found.sort(key=lambda x: x[0])
    return found


def extract_section(text: str, heading_pattern: str, level: int = 2) -> str:
    prefix = "#" * level
    start_pat = re.compile(rf"^{re.escape(prefix)}\s+{heading_pattern}", re.IGNORECASE)
    stop_pat = re.compile(rf"^#{{1,{level}}}\s+\S")
    out: list[str] = []
    inside = False
    for line in text.splitlines():
        if not inside:
            if start_pat.match(line.strip()):
                inside = True
                out.append(line)
        else:
            if stop_pat.match(line.strip()):
                break
            out.append(line)
    return "\n".join(out).strip()


def trim_to_word_cap(text: str, cap: int) -> str:
    """Trim line-by-line from the end while preserving markdown headers if text exceeds cap."""
    if count_words(text) <= cap:
        return text.strip()
    lines = text.splitlines()
    kept: list[str] = []
    used = 0
    for line in lines:
        w = count_words(line)
        if used + w > cap - 4 and kept:
            break
        kept.append(line)
        used += w
    return "\n".join(kept).strip()


def compress_active_characters(characters_path: Path) -> list[str]:
    """Compress only 'Đang hoạt động' characters into 1 concise line per character."""
    if not characters_path.is_file():
        return []
    raw = characters_path.read_text(encoding="utf-8")
    active = extract_section(raw, r"Đang\s+hoạt\s+động", level=2)
    if not active:
        return []

    rows: list[str] = []
    cur_name: str | None = None
    cur_bits: list[str] = []

    def _flush() -> None:
        if cur_name:
            summary = "; ".join(cur_bits[:3])
            rows.append(f"- **{cur_name}**: {summary}" if summary else f"- **{cur_name}**")

    for line in active.splitlines()[1:]:
        s = line.strip()
        if s.startswith("### "):
            _flush()
            cur_name = s[4:].strip()
            cur_bits = []
        elif cur_name and s.startswith("- "):
            cleaned = re.sub(r"^\-\s*\*\*([^*]+)\*\*\s*:?\s*", r"\1: ", s).strip()
            if cleaned and not cleaned.endswith("..."):
                cur_bits.append(cleaned[:90])
    _flush()
    return rows


def extract_bullet_lines(path: Path, max_lines: int = 12, exclude_headings: tuple[str, ...] = ()) -> list[str]:
    if not path.is_file():
        return []
    lines: list[str] = []
    skip = False
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        s = raw_line.strip()
        if s.startswith("#"):
            skip = any(h.lower() in s.lower() for h in exclude_headings)
            continue
        if skip or not s or s.startswith(">"):
            continue
        if s.startswith(("-", "*")):
            lines.append(s)
            if len(lines) >= max_lines:
                break
    return lines


def extract_priority_foreshadowing(continuity_text: str, target_chapter: int, active_arc_label: str) -> list[str]:
    nudges: list[str] = []
    arc_m = re.search(r"(\d+)", active_arc_label)
    active_arc_num = int(arc_m.group(1)) if arc_m else None

    for line in continuity_text.splitlines():
        s = line.strip()
        if not s.startswith("|") or re.match(r"^\|\s*-+", s):
            continue
        cells = [c.strip() for c in s.strip("|").split("|")]
        if len(cells) < 5:
            continue
        pb_id, planted_col, detail, arc_col, status = cells[:5]
        note = cells[5] if len(cells) >= 6 else ""
        if not re.search(r"đang\s+(?:mở|treo)", status, re.IGNORECASE):
            continue
        pm = re.search(r"(\d+)", planted_col)
        planted_ch = int(pm.group(1)) if pm else 0
        age = max(0, target_chapter - planted_ch) if planted_ch > 0 else 0
        row_arc_m = re.search(r"(\d+)", arc_col)
        arc_match = active_arc_num is not None and row_arc_m is not None and int(row_arc_m.group(1)) == active_arc_num

        if arc_match or age >= FORESHADOW_NUDGE_AGE:
            reason = f"tuổi {age}ch" if age >= FORESHADOW_NUDGE_AGE else arc_col
            extra = f" ({note[:50]})" if note else ""
            nudges.append(f"- **{pb_id}** [Ch.{planted_ch} | {reason}]: {detail[:80]}{extra}")
    return nudges


def find_arc_beat(project_dir: Path, target_chapter: int) -> tuple[str, str]:
    """Return (arc_label, exact_chapter_beat_block) without dumping the entire arc file."""
    cands: list[Path] = []
    arcs_dir = project_dir / "arcs"
    if arcs_dir.is_dir():
        cands.extend(sorted(arcs_dir.glob("*.md"), key=lambda p: (int(m.group(1)) if (m := re.search(r"(\d+)", p.stem)) else 9999, p.name)))
    if (project_dir / "outline.md").is_file():
        cands.append(project_dir / "outline.md")

    ch_pat = re.compile(rf"^\s*[-*]\s*\*\*Chương\s+0*{target_chapter}\b", re.IGNORECASE)
    next_pat = re.compile(r"^\s*[-*]\s*\*\*Chương\s+\d+\b|^#{1,3}\s+\S", re.IGNORECASE)

    for path in cands:
        lines = path.read_text(encoding="utf-8").splitlines()
        for idx, line in enumerate(lines):
            if ch_pat.match(line):
                beat = [line]
                for sub in lines[idx + 1 :]:
                    if next_pat.match(sub):
                        break
                    beat.append(sub)
                return path.stem, "\n".join(beat).strip()
    return (cands[-1].stem if cands else ""), ""


def extract_previous_tail(chapters: list[tuple[int, Path]], target_chapter: int, tail_lines: int) -> tuple[int | None, str]:
    prev_num = target_chapter - 1
    if prev_num < 1:
        return None, ""
    prev_path = next((p for n, p in chapters if n == prev_num), None)
    if prev_path is None:
        return None, ""
    body_text, _ = strip_metadata(prev_path.read_text(encoding="utf-8"))
    paras = [ln.strip() for ln in body_text.splitlines() if ln.strip() and ln.strip() not in ("* * *", "***", "---")]
    tail = paras[-tail_lines:] if len(paras) > tail_lines else paras
    return prev_num, "\n\n".join(tail)


def generate_snapshot_text(project_dir: Path, latest_chapter: int | None = None, profile: str | None = None) -> str:
    """Build a compact <= 700-word snapshot of current canon, MC, active cast, state, and open hooks."""
    cfg = load_chapter_config(anchor=project_dir, profile=profile)
    chapters = find_chapters(project_dir / "chapters")
    ch_num = latest_chapter if latest_chapter is not None else (chapters[-1][0] if chapters else 0)
    arc_label, _ = find_arc_beat(project_dir, ch_num + 1)

    bible_dir = project_dir / "bible"
    world_path = bible_dir / "world-rules.md"
    mc_path = bible_dir / "mc-sheet.md"
    chars_path = bible_dir / "characters.md"
    legacy_bible = project_dir / "story-bible.md"
    cont_path = project_dir / "continuity.md"

    parts: list[str] = [
        f"<!-- snapshot_chapter: {ch_num} | profile: {cfg.profile} -->",
        f"# Context Snapshot (Sau Chương {ch_num:03d} | {cfg.profile}: {cfg.target_min}-{cfg.target_max}w)",
    ]

    # 1. Current continuity state (highest priority)
    cont_text = cont_path.read_text(encoding="utf-8") if cont_path.is_file() else ""
    if cont_text:
        cur_state = extract_section(cont_text, r"Trạng\s+thái\s+hiện\s+tại", level=2)
        state_bullets = [ln.strip() for ln in cur_state.splitlines()[1:] if ln.strip().startswith("-")]
        if state_bullets:
            parts.extend(["", "## Trạng thái hiện tại", *state_bullets[:8]])

        nudges = extract_priority_foreshadowing(cont_text, ch_num + 1, arc_label)
        if nudges:
            parts.extend(["", "## Phục bút mở ưu tiên", *nudges[:6]])

    # 2. MC Sheet
    mc_bullets = extract_bullet_lines(mc_path, max_lines=8)
    if mc_bullets:
        parts.extend(["", "## MC Sheet", *mc_bullets])

    # 3. Active characters (1 line each)
    active_chars = compress_active_characters(chars_path)
    if active_chars:
        parts.extend(["", "## Nhân vật đang hoạt động", *active_chars[:8]])

    # 4. World rules (compact)
    world_bullets = extract_bullet_lines(world_path, max_lines=6, exclude_headings=("Từ điển thuật ngữ",))
    if not world_bullets and legacy_bible.is_file():
        world_bullets = extract_bullet_lines(legacy_bible, max_lines=8, exclude_headings=("Từ điển thuật ngữ",))
    if world_bullets:
        parts.extend(["", "## Quy tắc cốt lõi", *world_bullets])

    # 5. Closed arc summaries (lowest priority, trimmed first if over cap)
    if cont_text:
        arc_sum = extract_section(cont_text, r"Tóm\s+tắt\s+các\s+Arc", level=2)
        arc_bullets = [ln.strip() for ln in arc_sum.splitlines()[1:] if ln.strip().startswith("-")]
        if arc_bullets:
            parts.extend(["", "## Arc đã khép", *arc_bullets[-3:]])

    return trim_to_word_cap("\n".join(parts), SNAPSHOT_WORD_CAP) + "\n"


def save_snapshot(project_dir: Path, latest_chapter: int | None = None, profile: str | None = None) -> tuple[Path, int]:
    snap_text = generate_snapshot_text(project_dir, latest_chapter=latest_chapter, profile=profile)
    snap_path = project_dir / SNAPSHOT_FILENAME
    snap_path.write_text(snap_text, encoding="utf-8")
    return snap_path, count_words(snap_text)


def _extract_state_diff_lines(project_dir: Path, snap_text: str) -> list[str]:
    """Return bullets from mc-sheet.md and continuity.md not already present verbatim in snapshot."""
    snap_set = {ln.strip() for ln in snap_text.splitlines() if ln.strip().startswith("-")}
    fresh: list[str] = []

    cont_path = project_dir / "continuity.md"
    if cont_path.is_file():
        cur = extract_section(cont_path.read_text(encoding="utf-8"), r"Trạng\s+thái\s+hiện\s+tại", level=2)
        for ln in cur.splitlines()[1:]:
            s = ln.strip()
            if s.startswith("-") and s not in snap_set:
                fresh.append(s)

    mc_path = project_dir / "bible" / "mc-sheet.md"
    for s in extract_bullet_lines(mc_path, max_lines=8):
        if s not in snap_set:
            fresh.append(s)

    return fresh[:10]


def build_context(
    project_dir: Path,
    *,
    chapter: int | None = None,
    mode: str = "resume",
    tail_lines: int = 6,
    profile: str | None = None,
) -> str:
    if not project_dir.is_dir():
        raise FileNotFoundError(f"Project directory not found: {project_dir}")

    cfg = load_chapter_config(anchor=project_dir, profile=profile)
    chapters = find_chapters(project_dir / "chapters")
    latest_ch = chapters[-1][0] if chapters else 0
    target_ch = chapter if chapter is not None else (latest_ch + 1)

    arc_label, chapter_beat = find_arc_beat(project_dir, target_ch)
    cont_path = project_dir / "continuity.md"
    cont_text = cont_path.read_text(encoding="utf-8") if cont_path.is_file() else ""
    nudges = extract_priority_foreshadowing(cont_text, target_ch, arc_label) if cont_text else []

    header = [
        f"# Briefing Chương {target_ch:03d} ({mode} | {cfg.profile}: {cfg.target_min}-{cfg.target_max}w, {cfg.scenes} cảnh, {cfg.draft_passes} lượt)",
    ]

    # Mode 1: DELTA (same thread — zero static repetition)
    if mode == "delta":
        snap_path = project_dir / SNAPSHOT_FILENAME
        snap_text = snap_path.read_text(encoding="utf-8") if snap_path.is_file() else ""
        diff_lines = _extract_state_diff_lines(project_dir, snap_text)

        parts = list(header)
        if chapter_beat:
            parts.extend(["", f"## Beat Chương {target_ch:03d} ({arc_label})", chapter_beat])
        else:
            parts.extend(["", f"## Beat Chương {target_ch:03d}", f"*(Chưa có dàn ý Ch.{target_ch:03d}; khóa {cfg.scenes} cảnh nhân quả trước khi viết.)*"])
        if nudges:
            parts.extend(["", "## Phục bút tới hạn", *nudges[:5]])
        if diff_lines:
            parts.extend(["", "## Biến động trạng thái mới", *diff_lines])
        elif not snap_text and cont_text:
            cur = extract_section(cont_text, r"Trạng\s+thái\s+hiện\s+tại", level=2)
            bullets = [ln.strip() for ln in cur.splitlines()[1:] if ln.strip().startswith("-")]
            if bullets:
                parts.extend(["", "## Trạng thái hiện tại", *bullets[:6]])
        return "\n".join(parts).strip() + "\n"

    # Mode 2: RESUME (fresh thread / scheduled run — hard cap <= 1,100 words)
    snap_path = project_dir / SNAPSHOT_FILENAME
    snap_text = snap_path.read_text(encoding="utf-8").strip() if snap_path.is_file() else generate_snapshot_text(project_dir, latest_ch, profile).strip()
    prev_num, prev_tail = extract_previous_tail(chapters, target_ch, tail_lines)

    parts = list(header)
    if chapter_beat:
        parts.extend(["", f"## Beat Chương {target_ch:03d} ({arc_label})", chapter_beat])
    if nudges and "## Phục bút" not in snap_text:
        parts.extend(["", "## Phục bút tới hạn", *nudges[:5]])
    parts.extend(["", snap_text])
    if prev_num is not None and prev_tail:
        tail_budget = max(120, RESUME_WORD_CAP - count_words("\n".join(parts)) - 15)
        trimmed_tail = trim_to_word_cap(prev_tail, tail_budget)
        if trimmed_tail:
            parts.extend(["", f"## Nối mạch từ cuối Chương {prev_num:03d}", trimmed_tail])

    return trim_to_word_cap("\n".join(parts), RESUME_WORD_CAP) + "\n"


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Save compact context-snapshot.md or compile a lean delta/resume briefing.")
    p.add_argument("project_dir", type=Path, help="Novel project directory.")
    p.add_argument("--chapter", type=int, default=None, help="Target chapter number (default: latest + 1).")
    p.add_argument("--mode", choices=("resume", "delta"), default="resume", help="'resume' for new thread/scheduled run (<=1,100w); 'delta' for same thread (~300w, no repetition).")
    p.add_argument("--save-snapshot", action="store_true", help="Write/refresh context-snapshot.md (<=700 words) and exit.")
    p.add_argument("--tail-lines", type=int, default=6, help="Trailing paragraphs from previous chapter in resume mode (default: 6).")
    p.add_argument("--profile", choices=sorted(PROFILES.keys()), default=None)
    p.add_argument("--out", type=Path, default=None, help="Optional output file path.")
    return p


def main(argv: Iterable[str] | None = None) -> int:
    configure_utf8_stdout()
    args = build_parser().parse_args(list(argv) if argv is not None else None)
    try:
        if args.save_snapshot:
            snap_path, wc = save_snapshot(args.project_dir, latest_chapter=args.chapter, profile=args.profile)
            print(f"SAVED | {snap_path.name} | {wc}w (cap {SNAPSHOT_WORD_CAP}w)")
            return 0
        packet = build_context(
            args.project_dir,
            chapter=args.chapter,
            mode=args.mode,
            tail_lines=args.tail_lines,
            profile=args.profile,
        )
    except (FileNotFoundError, ValueError) as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        return 1

    if args.out is not None:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(packet, encoding="utf-8")
        print(f"WROTE | {args.out} | {count_words(packet)}w ({args.mode})")
    else:
        print(packet)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
