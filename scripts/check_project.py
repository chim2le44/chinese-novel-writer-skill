#!/usr/bin/env python3
"""Project-level mechanical auditor for Vietnamese Chinese-style web novels (1-200+ chapters).

Checks:
1. Chapter inventory: total/average words, average dialogue ratio, missing chapter numbers,
   and chapters outside active profile bounds (from novel.config.json or default 'dai-chuong').
2. Stale foreshadowing in continuity.md: flags open threads untouched for >30 chapters.
3. Full-range deceased character guard: scans all chapters AFTER death chapter for '[Đã chết]' names.
4. Terminology consistency audit: checks canonical multi-word terms from 'Từ điển thuật ngữ'
   for case or diacritic spelling drift across chapters.
5. Macro pacing & ending-rotation audit: flags 3+ consecutive identical chapter ending forms or
   4+ consecutive identical pressure types in arcs/arc-*.md or outline.md.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from pathlib import Path
from typing import Iterable

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from check_chapter import (  # noqa: E402
    compute_dialogue_ratio,
    count_words,
    split_paragraphs,
    strip_metadata,
)
from config_loader import (  # noqa: E402
    PROFILES,
    ChapterConfig,
    configure_utf8_stdout,
    load_chapter_config,
)

STALE_FORESHADOW_GAP = 30


def parse_chapter_number(path: Path) -> int | None:
    match = re.search(r"chuong[-_]?(\d+)\.md$", path.name, re.IGNORECASE)
    return int(match.group(1)) if match else None


def _strip_accents(text: str) -> str:
    nfd = unicodedata.normalize("NFD", text)
    cleaned = "".join(ch for ch in nfd if unicodedata.category(ch) != "Mn")
    return cleaned.replace("đ", "d").replace("Đ", "D")


def audit_chapters(
    chapters_dir: Path,
    config: ChapterConfig,
) -> tuple[list[tuple[int, Path, int, float, str]], list[str], list[str]]:
    fails: list[str] = []
    warns: list[str] = []
    records: list[tuple[int, Path, int, float, str]] = []

    if not chapters_dir.is_dir():
        fails.append(f"Missing chapters directory: {chapters_dir}")
        return records, fails, warns

    for file_path in sorted(chapters_dir.glob("*.md")):
        num = parse_chapter_number(file_path)
        if num is None:
            continue
        raw = file_path.read_text(encoding="utf-8")
        body_text, body_lines = strip_metadata(raw)
        wc = count_words(body_text)
        paragraphs = split_paragraphs(body_lines)
        d_ratio = compute_dialogue_ratio(paragraphs, wc)
        records.append((num, file_path, wc, d_ratio, body_text))

    records.sort(key=lambda item: item[0])
    if not records:
        warns.append("No chapters matching chuong-NNN.md found yet.")
        return records, fails, warns

    found_nums = {num for num, _, _, _, _ in records}
    max_num = records[-1][0]
    missing = [n for n in range(1, max_num + 1) if n not in found_nums]
    if missing:
        fails.append(f"Missing chapter numbers in sequence 1..{max_num}: {missing}")

    for num, path, wc, _, _ in records:
        if wc < config.hard_floor:
            fails.append(
                f"Chương {num:03d} ({path.name}): {wc} words < hard floor ({config.hard_floor}) for profile '{config.profile}'."
            )
        elif wc > config.hard_ceiling:
            fails.append(
                f"Chương {num:03d} ({path.name}): {wc} words > hard ceiling ({config.hard_ceiling}) for profile '{config.profile}'."
            )

    return records, fails, warns


def audit_foreshadowing(continuity_path: Path, latest_chapter: int) -> list[str]:
    warns: list[str] = []
    if not continuity_path.is_file() or latest_chapter <= 0:
        return warns

    text = continuity_path.read_text(encoding="utf-8")
    for line_no, line in enumerate(text.splitlines(), start=1):
        stripped = line.strip()
        if not stripped.startswith("|") or re.match(r"^\|\s*-+", stripped):
            continue
        cells = [cell.strip() for cell in stripped.strip("|").split("|")]
        if len(cells) < 5:
            continue
        pb_id, planted_col, detail, _arc, status = cells[:5]
        if not re.search(r"đang\s+(?:mở|treo)", status, re.IGNORECASE):
            continue
        m = re.search(r"(\d+)", planted_col)
        if not m:
            continue
        planted_ch = int(m.group(1))
        age = latest_chapter - planted_ch
        if age > STALE_FORESHADOW_GAP:
            warns.append(
                f"Stale foreshadowing {pb_id} (continuity.md L{line_no}): planted at Ch. {planted_ch}, "
                f"still open at Ch. {latest_chapter} ({age} chapters old > {STALE_FORESHADOW_GAP}): {detail[:70]}"
            )
    return warns


def find_deceased_characters(project_dir: Path) -> list[tuple[str, int]]:
    """Return list of (character_name, death_chapter_or_0) for '[Đã chết]' entries."""
    candidates = [project_dir / "bible" / "characters.md", project_dir / "story-bible.md"]
    found: dict[str, int] = {}
    for path in candidates:
        if not path.is_file():
            continue
        for line in path.read_text(encoding="utf-8").splitlines():
            if "[đã chết]" not in line.lower():
                continue
            m = re.search(
                r"(?:^#+\s*|^[-*]\s*\*{0,2})([^*\[\n]+?)(?:\*{0,2})\s*\[Đã\s+chết\]",
                line.strip(),
                re.IGNORECASE,
            )
            if not m:
                continue
            name = m.group(1).strip(" :-")
            if len(name) < 2:
                continue
            ch_m = re.search(r"(?:Chết\s+tại|Ch\.|Chương)\s*(?:Ch\.|Chương)?\s*(\d+)", line, re.IGNORECASE)
            death_ch = int(ch_m.group(1)) if ch_m else 0
            found[name] = max(found.get(name, 0), death_ch)
    return sorted(found.items())


def audit_deceased_characters(
    project_dir: Path,
    records: list[tuple[int, Path, int, float, str]],
) -> list[str]:
    warns: list[str] = []
    if not records:
        return warns
    deceased = find_deceased_characters(project_dir)
    if not deceased:
        return warns

    for name, death_ch in deceased:
        pat = re.compile(rf"(?<!\w){re.escape(name)}(?!\w)", re.UNICODE)
        if death_ch > 0:
            target_records = [rec for rec in records if rec[0] > death_ch]
        else:
            target_records = [records[-1]]

        hit_chapters = [f"Ch. {num:03d}" for num, _, _, _, body in target_records if pat.search(body)]
        if hit_chapters:
            since_note = f" (died Ch. {death_ch})" if death_ch > 0 else ""
            warns.append(
                f"Deceased character '{name}'{since_note} appears in {', '.join(hit_chapters)}; "
                "verify flashback/mention and not a continuity error."
            )
    return warns


def extract_canonical_terms(project_dir: Path) -> list[str]:
    """Extract multi-word canonical terms from 'Từ điển thuật ngữ' sections."""
    candidates = [project_dir / "bible" / "world-rules.md", project_dir / "story-bible.md"]
    terms: list[str] = []
    for path in candidates:
        if not path.is_file():
            continue
        lines = path.read_text(encoding="utf-8").splitlines()
        in_glossary = False
        for line in lines:
            stripped = line.strip()
            if re.match(r"^(?:#{2,4}\s+|[-*]\s*\*\*)Từ\s+điển\s+thuật\s+ngữ", stripped, re.IGNORECASE):
                in_glossary = True
                continue
            if in_glossary:
                if stripped.startswith("#"):
                    in_glossary = False
                    continue
                m = re.match(r"^[-*]\s*(?:\*\*([^*:\n]{4,50}?)\*\*|([^:*\n>]{4,50}?))\s*(?::|->)", stripped)
                if m:
                    term = (m.group(1) or m.group(2) or "").strip()
                    if len(term.split()) >= 2 and not term.lower().startswith("thuật ngữ"):
                        terms.append(term)
    return sorted(set(terms))


def audit_terminology(
    project_dir: Path,
    records: list[tuple[int, Path, int, float, str]],
) -> list[str]:
    """Flag diacritic or casing drift against canonical multi-word terms."""
    warns: list[str] = []
    terms = extract_canonical_terms(project_dir)
    if not terms or not records:
        return warns

    for term in terms:
        norm_ascii = _strip_accents(term).lower()
        word_len = len(term.split())
        # Build accent-insensitive regex matching same word count
        ascii_words = re.escape(norm_ascii).replace(r"\ ", r"\s+")
        for num, path, _, _, body in records:
            # Find candidate n-grams via accent-stripped parallel index
            body_words = re.findall(r"[^\W_]+", body, flags=re.UNICODE)
            if len(body_words) < word_len:
                continue
            drifts: set[str] = set()
            for i in range(len(body_words) - word_len + 1):
                chunk = " ".join(body_words[i : i + word_len])
                if _strip_accents(chunk).lower() == norm_ascii and chunk != term:
                    drifts.add(chunk)
            if drifts:
                sample = ", ".join(sorted(drifts)[:3])
                warns.append(
                    f"Terminology drift in Chương {num:03d} ({path.name}): expected '{term}', found {sample}."
                )
    return warns


def audit_arc_pacing(project_dir: Path) -> list[str]:
    """Warn if 3+ consecutive chapters share the same ending form or 4+ share the same pressure type."""
    warns: list[str] = []
    files: list[Path] = []
    arcs_dir = project_dir / "arcs"
    if arcs_dir.is_dir():
        files.extend(sorted(arcs_dir.glob("*.md")))
    outline_file = project_dir / "outline.md"
    if outline_file.is_file():
        files.append(outline_file)

    pressures: list[tuple[str, str]] = []
    endings: list[tuple[str, str]] = []

    for path in files:
        current_ch = path.stem
        for line in path.read_text(encoding="utf-8").splitlines():
            ch_m = re.match(r"^\s*[-*]\s*\*\*(Chương\s+\d+)[^*]*\*\*(.*)$", line, re.IGNORECASE)
            if ch_m:
                current_ch = ch_m.group(1)
                tail = ch_m.group(2)
                p_m = re.search(r"Loại\s+áp\s+lực\s*:\s*([^)\n]+)", tail, re.IGNORECASE)
                if p_m:
                    pressures.append((current_ch, p_m.group(1).strip(" )*").lower()))
                continue
            p_m2 = re.search(r"Loại\s+áp\s+lực\s*:\s*([^\n]+)", line, re.IGNORECASE)
            if p_m2:
                pressures.append((current_ch, p_m2.group(1).strip(" )*").lower()))
            e_m = re.search(r"Kiểu\s+kết\s+chương\s*:\s*\*?\*?\s*([^\n]+)", line, re.IGNORECASE)
            if e_m:
                raw_end = re.sub(r"[\[\]*]", "", e_m.group(1)).strip().lower()
                # Normalize to first phrase before punctuation/parenthesis
                short_end = re.split(r"[(—–:/-]", raw_end)[0].strip()
                if short_end:
                    endings.append((current_ch, short_end))

    def _check_runs(items: list[tuple[str, str]], limit: int, label: str) -> None:
        if not items:
            return
        run_val = items[0][1]
        run_chs = [items[0][0]]
        for ch, val in items[1:]:
            if val == run_val:
                run_chs.append(ch)
            else:
                if len(run_chs) >= limit:
                    warns.append(
                        f"Macro pacing monotony ({label}): '{run_val}' repeated {len(run_chs)}x in a row ({run_chs[0]} -> {run_chs[-1]})."
                    )
                run_val = val
                run_chs = [ch]
        if len(run_chs) >= limit:
            warns.append(
                f"Macro pacing monotony ({label}): '{run_val}' repeated {len(run_chs)}x in a row ({run_chs[0]} -> {run_chs[-1]})."
            )

    _check_runs(endings, 3, "Kiểu kết chương")
    _check_runs(pressures, 4, "Loại áp lực")
    return warns


def audit_project(
    project_dir: Path,
    *,
    profile: str | None = None,
    config_path: Path | None = None,
) -> dict:
    if not project_dir.is_dir():
        return {
            "status": "FAIL",
            "status_detail": "FAIL",
            "project_dir": str(project_dir),
            "fails": [f"Project directory not found: {project_dir}"],
            "warns": [],
            "chapter_count": 0,
            "latest_chapter": 0,
            "total_words": 0,
            "avg_words": 0,
            "avg_dialogue_ratio": 0.0,
            "profile": profile or "dai-chuong",
        }

    cfg = load_chapter_config(anchor=project_dir, config_path=config_path, profile=profile)
    records, fails, warns = audit_chapters(project_dir / "chapters", cfg)
    latest_ch = records[-1][0] if records else 0

    warns.extend(audit_foreshadowing(project_dir / "continuity.md", latest_ch))
    warns.extend(audit_deceased_characters(project_dir, records))
    warns.extend(audit_terminology(project_dir, records))
    warns.extend(audit_arc_pacing(project_dir))

    total_words = sum(wc for _, _, wc, _, _ in records)
    avg_words = round(total_words / len(records)) if records else 0
    avg_dialogue = round(sum(dr for _, _, _, dr, _ in records) / len(records), 4) if records else 0.0
    status_detail = "FAIL" if fails else ("PASS (with warnings)" if warns else "PASS")

    return {
        "status": "FAIL" if fails else "PASS",
        "status_detail": status_detail,
        "project_dir": str(project_dir),
        "profile": cfg.profile,
        "hard_bounds": [cfg.hard_floor, cfg.hard_ceiling],
        "chapter_count": len(records),
        "latest_chapter": latest_ch,
        "total_words": total_words,
        "avg_words": avg_words,
        "avg_dialogue_ratio": avg_dialogue,
        "fails": fails,
        "warns": warns,
    }


def format_report(result: dict) -> str:
    lines = [
        f"=== Project Audit: {result['project_dir']} ===",
        (
            f"Profile: {result['profile']} | Chapters: {result['chapter_count']} "
            f"(latest: Ch. {result['latest_chapter']:03d}) | Total words: {result['total_words']:,} | "
            f"Avg: {result['avg_words']:,} words/ch | Avg dialogue: {result['avg_dialogue_ratio'] * 100:.1f}%"
        ),
    ]
    if result["fails"]:
        lines.append(f"\nFAIL ({len(result['fails'])}):")
        for item in result["fails"]:
            lines.append(f"  - {item}")
    if result["warns"]:
        lines.append(f"\nWARN ({len(result['warns'])}):")
        for item in result["warns"]:
            lines.append(f"  - {item}")
    lines.append(f"\nSTATUS: {result['status_detail']}")
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Audit a Vietnamese Chinese-style web novel project for chapter bounds, canon drift, deceased characters, stale foreshadowing, and ending monotony."
    )
    parser.add_argument("project_dir", type=Path, help="Path to the novel project directory.")
    parser.add_argument("--profile", choices=sorted(PROFILES.keys()), default=None, help="Override length profile.")
    parser.add_argument("--config", type=Path, default=None, help="Explicit path to novel.config.json.")
    parser.add_argument("--json", action="store_true", help="Output structured JSON report.")
    return parser


def main(argv: Iterable[str] | None = None) -> int:
    configure_utf8_stdout()
    args = build_parser().parse_args(list(argv) if argv is not None else None)
    try:
        result = audit_project(args.project_dir, profile=args.profile, config_path=args.config)
    except (ValueError, json.JSONDecodeError) as exc:
        print(f"FAIL: Invalid configuration: {exc}", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(format_report(result))
    return 0 if result["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
