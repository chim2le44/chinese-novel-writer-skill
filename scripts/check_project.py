#!/usr/bin/env python3
"""Fast project-level canon & macro-pacing auditor for chinese-novel-writer (1-200+ chapters)."""

from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from pathlib import Path
from typing import Any, Iterable

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from check_chapter import (  # noqa: E402
    PROFILES,
    ChapterConfig,
    compute_dialogue_ratio,
    configure_utf8_stdout,
    count_words,
    load_chapter_config,
    split_paragraphs,
    strip_metadata,
)

STALE_FORESHADOW_GAP = 30
DEFAULT_RECENT_WINDOW = 10

_VI_GROUPS: tuple[tuple[str, str], ...] = (
    ("àáảãạăằắẳẵặâầấẫậẩ", "a"),
    ("èéẻẽẹêềếểễệ", "e"),
    ("ìíỉĩị", "i"),
    ("òóỏõọôồốổỗộơờớởỡợ", "o"),
    ("ùúủũụưừứửữự", "u"),
    ("ỳýỷỹỵ", "y"),
    ("đ", "d"),
)
_FOLD_DICT: dict[int, str] = {}
for _chars, _ascii in _VI_GROUPS:
    for _ch in _chars:
        _FOLD_DICT[ord(_ch)] = _ascii
        _FOLD_DICT[ord(_ch.upper())] = _ascii
_FOLD_TABLE = str.maketrans(_FOLD_DICT)


def fold_vi_1to1(text: str) -> tuple[str, str]:
    """Return (nfc_text, same_length_ascii_lower_folded_text) for fast O(N) regex matching."""
    nfc = unicodedata.normalize("NFC", text)
    return nfc, nfc.translate(_FOLD_TABLE).lower()


def parse_chapter_number(path: Path) -> int | None:
    m = re.search(r"chuong[-_]?(\d+)\.md$", path.name, re.IGNORECASE)
    return int(m.group(1)) if m else None


def audit_chapters(chapters_dir: Path, cfg: ChapterConfig) -> tuple[list[tuple[int, Path, int, float, str]], list[str], list[str]]:
    fails, warns = [], []
    records: list[tuple[int, Path, int, float, str]] = []
    if not chapters_dir.is_dir():
        return records, [f"Missing chapters directory: {chapters_dir}"], warns

    for p in sorted(chapters_dir.glob("*.md")):
        num = parse_chapter_number(p)
        if num is None:
            continue
        body, lines = strip_metadata(p.read_text(encoding="utf-8"))
        wc = count_words(body)
        d_ratio = compute_dialogue_ratio(split_paragraphs(lines), wc)
        records.append((num, p, wc, d_ratio, body))

    records.sort(key=lambda x: x[0])
    if not records:
        return records, fails, ["No chapters matching chuong-NNN.md found yet."]

    found = {n for n, _, _, _, _ in records}
    max_num = records[-1][0]
    missing = [n for n in range(1, max_num + 1) if n not in found]
    if missing:
        fails.append(f"Missing chapter numbers in 1..{max_num}: {missing}")

    for n, p, wc, _, _ in records:
        if wc < cfg.hard_floor:
            fails.append(f"Ch.{n:03d} ({p.name}): {wc}w < floor {cfg.hard_floor} ({cfg.profile}).")
        elif wc > cfg.hard_ceiling:
            fails.append(f"Ch.{n:03d} ({p.name}): {wc}w > ceiling {cfg.hard_ceiling} ({cfg.profile}).")
    return records, fails, warns


def audit_foreshadowing(continuity_path: Path, latest_ch: int) -> list[str]:
    warns: list[str] = []
    if not continuity_path.is_file() or latest_ch <= 0:
        return warns
    for ln, line in enumerate(continuity_path.read_text(encoding="utf-8").splitlines(), 1):
        s = line.strip()
        if not s.startswith("|") or re.match(r"^\|\s*-+", s):
            continue
        cells = [c.strip() for c in s.strip("|").split("|")]
        if len(cells) < 5 or not re.search(r"đang\s+(?:mở|treo)", cells[4], re.IGNORECASE):
            continue
        m = re.search(r"(\d+)", cells[1])
        if not m:
            continue
        planted = int(m.group(1))
        age = latest_ch - planted
        if age > STALE_FORESHADOW_GAP:
            warns.append(f"Stale foreshadowing {cells[0]} (continuity L{ln}): Ch.{planted} -> Ch.{latest_ch} ({age}ch > {STALE_FORESHADOW_GAP}): {cells[2][:60]}")
    return warns


def find_deceased_characters(project_dir: Path) -> list[tuple[str, int]]:
    found: dict[str, int] = {}
    for path in (project_dir / "bible" / "characters.md", project_dir / "story-bible.md"):
        if not path.is_file():
            continue
        for line in path.read_text(encoding="utf-8").splitlines():
            if "[đã chết]" not in line.lower():
                continue
            m = re.search(r"(?:^#+\s*|^[-*]\s*\*{0,2})([^*\[\n]+?)(?:\*{0,2})\s*\[Đã\s+chết\]", line.strip(), re.IGNORECASE)
            if not m:
                continue
            name = m.group(1).strip(" :-")
            if len(name) < 2:
                continue
            cm = re.search(r"(?:Chết\s+tại|Ch\.|Chương)\s*(?:Ch\.|Chương)?\s*(\d+)", line, re.IGNORECASE)
            death_ch = int(cm.group(1)) if cm else 0
            found[name] = max(found.get(name, 0), death_ch)
    return sorted(found.items())


def audit_deceased_characters(project_dir: Path, records: list[tuple[int, Path, int, float, str]]) -> list[str]:
    warns: list[str] = []
    if not records:
        return warns
    for name, death_ch in find_deceased_characters(project_dir):
        pat = re.compile(rf"(?<!\w){re.escape(name)}(?!\w)", re.UNICODE)
        targets = [r for r in records if r[0] > death_ch] if death_ch > 0 else [records[-1]]
        hits = [f"Ch.{n:03d}" for n, _, _, _, body in targets if pat.search(body)]
        if hits:
            note = f" (died Ch.{death_ch})" if death_ch > 0 else ""
            warns.append(f"Deceased '{name}'{note} appears in {', '.join(hits)}; verify flashback vs error.")
    return warns


def extract_canonical_terms(project_dir: Path) -> list[str]:
    terms: list[str] = []
    for path in (project_dir / "bible" / "world-rules.md", project_dir / "story-bible.md"):
        if not path.is_file():
            continue
        in_gloss = False
        for raw_line in path.read_text(encoding="utf-8").splitlines():
            s = raw_line.strip()
            if re.match(r"^(?:#{2,4}\s+|[-*]\s*\*\*)Từ\s+điển\s+thuật\s+ngữ", s, re.IGNORECASE):
                in_gloss = True
                continue
            if not in_gloss:
                continue
            if s.startswith("#"):
                in_gloss = False
                continue
            m = re.match(r"^[-*]\s*(?:\*\*([^*:\n]{4,50}?)\*\*|([^:*\n>]{4,50}?))\s*(?::|->)", s)
            if m:
                term = (m.group(1) or m.group(2) or "").strip()
                if len(term.split()) >= 2 and not term.lower().startswith("thuật ngữ"):
                    terms.append(unicodedata.normalize("NFC", term))
    return sorted(set(terms))


def audit_terminology(
    project_dir: Path,
    records: list[tuple[int, Path, int, float, str]],
    recent: int | None = DEFAULT_RECENT_WINDOW,
) -> list[str]:
    """Single-pass compiled regex terminology drift check (O(N) per chapter)."""
    warns: list[str] = []
    terms = extract_canonical_terms(project_dir)
    if not terms or not records:
        return warns

    folded_to_canon: dict[str, str] = {}
    regex_parts: list[str] = []
    for term in terms:
        _, folded = fold_vi_1to1(term)
        key = re.sub(r"\s+", " ", folded)
        folded_to_canon[key] = term
        regex_parts.append(re.escape(key).replace(r"\ ", r"\s+"))

    combined_re = re.compile(r"(?<!\w)(?:" + "|".join(regex_parts) + r")(?!\w)", re.UNICODE)
    scope = records[-recent:] if (recent is not None and recent > 0) else records

    for num, path, _, _, body in scope:
        nfc_body, folded_body = fold_vi_1to1(body)
        if len(nfc_body) != len(folded_body):
            continue
        drifts: dict[str, set[str]] = {}
        for m in combined_re.finditer(folded_body):
            matched_key = re.sub(r"\s+", " ", m.group(0))
            canon = folded_to_canon.get(matched_key)
            if canon is None:
                continue
            actual = re.sub(r"\s+", " ", nfc_body[m.start() : m.end()])
            if actual != canon:
                drifts.setdefault(canon, set()).add(actual)
        for canon, bad_set in sorted(drifts.items()):
            warns.append(f"Terminology drift Ch.{num:03d} ({path.name}): expected '{canon}', found {', '.join(sorted(bad_set)[:3])}.")
    return warns


def audit_arc_pacing(project_dir: Path) -> list[str]:
    warns: list[str] = []
    files: list[Path] = []
    if (project_dir / "arcs").is_dir():
        files.extend(sorted((project_dir / "arcs").glob("*.md")))
    if (project_dir / "outline.md").is_file():
        files.append(project_dir / "outline.md")

    pressures: list[tuple[str, str]] = []
    endings: list[tuple[str, str]] = []
    for p in files:
        cur_ch = p.stem
        for line in p.read_text(encoding="utf-8").splitlines():
            cm = re.match(r"^\s*[-*]\s*\*\*(Chương\s+\d+)[^*]*\*\*(.*)$", line, re.IGNORECASE)
            if cm:
                cur_ch = cm.group(1)
                pm = re.search(r"Loại\s+áp\s+lực\s*:\s*([^)\n]+)", cm.group(2), re.IGNORECASE)
                if pm:
                    pressures.append((cur_ch, pm.group(1).strip(" )*").lower()))
                continue
            pm2 = re.search(r"Loại\s+áp\s+lực\s*:\s*([^\n]+)", line, re.IGNORECASE)
            if pm2:
                pressures.append((cur_ch, pm2.group(1).strip(" )*").lower()))
            em = re.search(r"Kiểu\s+kết\s+chương\s*:\s*\*?\*?\s*([^\n]+)", line, re.IGNORECASE)
            if em:
                short = re.split(r"[(—–:/-]", re.sub(r"[\[\]*]", "", em.group(1)).strip().lower())[0].strip()
                if short:
                    endings.append((cur_ch, short))

    def _runs(items: list[tuple[str, str]], limit: int, label: str) -> None:
        if not items:
            return
        val, chs = items[0][1], [items[0][0]]
        for ch, v in items[1:]:
            if v == val:
                chs.append(ch)
            else:
                if len(chs) >= limit:
                    warns.append(f"Macro pacing monotony ({label}): '{val}' {len(chs)}x ({chs[0]} -> {chs[-1]}).")
                val, chs = v, [ch]
        if len(chs) >= limit:
            warns.append(f"Macro pacing monotony ({label}): '{val}' {len(chs)}x ({chs[0]} -> {chs[-1]}).")

    _runs(endings, 3, "Kiểu kết chương")
    _runs(pressures, 4, "Loại áp lực")
    return warns


def audit_project(
    project_dir: Path,
    *,
    profile: str | None = None,
    config_path: Path | None = None,
    recent: int | None = DEFAULT_RECENT_WINDOW,
) -> dict[str, Any]:
    if not project_dir.is_dir():
        return {"status": "FAIL", "status_detail": "FAIL", "project_dir": str(project_dir), "fails": [f"Not found: {project_dir}"], "warns": [], "chapter_count": 0, "latest_chapter": 0, "total_words": 0, "avg_words": 0, "avg_dialogue_ratio": 0.0, "profile": profile or "dai-chuong"}

    cfg = load_chapter_config(anchor=project_dir, config_path=config_path, profile=profile)
    records, fails, warns = audit_chapters(project_dir / "chapters", cfg)
    latest = records[-1][0] if records else 0
    warns.extend(audit_foreshadowing(project_dir / "continuity.md", latest))
    warns.extend(audit_deceased_characters(project_dir, records))
    warns.extend(audit_terminology(project_dir, records, recent=recent))
    warns.extend(audit_arc_pacing(project_dir))

    tot_w = sum(wc for _, _, wc, _, _ in records)
    avg_w = round(tot_w / len(records)) if records else 0
    avg_d = round(sum(dr for _, _, _, dr, _ in records) / len(records), 4) if records else 0.0
    return {
        "status": "FAIL" if fails else "PASS",
        "status_detail": "FAIL" if fails else ("PASS (with warnings)" if warns else "PASS"),
        "project_dir": str(project_dir),
        "profile": cfg.profile,
        "terminology_scope": f"recent-{recent}" if recent else "all",
        "chapter_count": len(records),
        "latest_chapter": latest,
        "total_words": tot_w,
        "avg_words": avg_w,
        "avg_dialogue_ratio": avg_d,
        "fails": fails,
        "warns": warns,
    }


def format_report(res: dict[str, Any], verbose: bool = False) -> str:
    summary = (
        f"{res['status']} | {res['chapter_count']} ch (Ch.{res['latest_chapter']:03d}) | "
        f"avg {res['avg_words']:,}w ({res['profile']}) | dlg {res['avg_dialogue_ratio']*100:.1f}% | "
        f"{len(res['fails'])} FAIL / {len(res['warns'])} WARN"
    )
    if not verbose and not res["fails"] and not res["warns"]:
        return summary
    lines = [summary]
    if verbose:
        lines.append(f"Total words: {res['total_words']:,} | Term scan: {res.get('terminology_scope', 'recent')}")
    for item in res["fails"]:
        lines.append(f"  [FAIL] {item}")
    for item in res["warns"]:
        lines.append(f"  [WARN] {item}")
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Audit project chapter bounds, foreshadowing, deceased characters, terminology drift, and ending rotation.")
    p.add_argument("project_dir", type=Path)
    p.add_argument("--profile", choices=sorted(PROFILES.keys()), default=None)
    p.add_argument("--config", type=Path, default=None)
    p.add_argument("--recent", type=int, default=DEFAULT_RECENT_WINDOW, help="Chapters to scan for terminology drift (default: 10).")
    p.add_argument("--all", dest="scan_all", action="store_true", help="Scan ALL chapters for terminology drift (use at Volume/Book end).")
    p.add_argument("--verbose", action="store_true")
    p.add_argument("--json", action="store_true")
    return p


def main(argv: Iterable[str] | None = None) -> int:
    configure_utf8_stdout()
    args = build_parser().parse_args(list(argv) if argv is not None else None)
    recent_window = None if args.scan_all else args.recent
    try:
        res = audit_project(args.project_dir, profile=args.profile, config_path=args.config, recent=recent_window)
    except (ValueError, json.JSONDecodeError) as exc:
        print(f"FAIL: Invalid config: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(res, ensure_ascii=False, indent=2) if args.json else format_report(res, verbose=args.verbose))
    return 0 if res["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
