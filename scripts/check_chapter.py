#!/usr/bin/env python3
"""Deterministic quality checker for Vietnamese Chinese-style novel chapters."""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable

CONVERT_ESE_PHRASES: tuple[str, ...] = (
    "bán thưởng",
    "hảo gia hỏa",
    "bất quá",
    "nhưng mà là",
    "cái gì quỷ",
    "trực tiếp chính là",
    "nhìn xem hắn",
    "nhìn xem nàng",
    "nhìn xem y",
    "cư nhiên",
    "dĩ nhiên là",
    "tựa hồ là",
    "bỗng nhiên ở giữa",
    "lập tức liền",
    "lập tức chính là",
    "sau một lát công phu",
    "trong lòng thầm nghĩ",
    "không khỏi thầm nghĩ",
    "một cái tiếng",
    "một cái ánh mắt",
    "một cái nụ cười",
    "người nào đó",
    "còn không đợi hắn",
)

AI_CONTRAST_PATTERNS: tuple[tuple[str, str], ...] = (
    ("không phải ... mà là", r"(?<!\w)không\s+phải\s+[^\n.!?]{1,80}\s+mà\s+là(?!\w)"),
    ("không chỉ ... mà còn", r"(?<!\w)không\s+chỉ\s+[^\n.!?]{1,80}\s+mà\s+còn(?!\w)"),
    ("đây không phải ... đây là", r"(?<!\w)đây\s+không\s+phải\s+[^\n.!?]{1,60}\s+đây\s+là(?!\w)"),
)

AI_PHYSICAL_CLICHES: tuple[str, ...] = (
    "hít một hơi thật sâu",
    "luồng điện chạy dọc sống lưng",
    "đồng tử co rút",
    "khóe môi nhếch lên",
    "khóe miệng cong lên",
    "siết chặt nắm tay",
    "tim đập lỡ một nhịp",
    "ánh mắt lóe lên tia",
    "thở ra một hơi nặng nề",
    "không khí như đông cứng",
)

MEANINGLESS_ENDING_PHRASES: tuple[str, ...] = (
    "bánh xe vận mệnh",
    "mọi chuyện chỉ mới bắt đầu",
    "mọi thứ chỉ mới bắt đầu",
    "mọi thứ đã thay đổi",
    "con đường phía trước còn",
    "thử thách thật sự",
    "từ khoảnh khắc đó",
    "một chương mới",
    "chìm vào giấc ngủ",
    "kết thúc một ngày",
    "tắt đèn đi ngủ",
    "một bóng đen lướt qua",
    "mỉm cười đầy ẩn ý",
    "bóng lưng khuất dần trong màn đêm",
    "không biết rằng",
)

DASH_PATTERN = re.compile(r"[—–]|(?<!-)\s--\s(?!-)")
WORD_TOKEN_RE = re.compile(r"\w", re.UNICODE)


@dataclass
class Issue:
    severity: str  # "FAIL" or "WARN"
    category: str
    line: int | None
    message: str


def _phrase_regex(phrase: str) -> re.Pattern[str]:
    escaped = re.escape(phrase).replace(r"\ ", r"\s+")
    return re.compile(rf"(?<!\w){escaped}(?!\w)", re.IGNORECASE | re.UNICODE)


def extract_body_lines(raw_text: str) -> list[tuple[int, str]]:
    """Return (1-based original line number, line text) for chapter prose body."""
    lines = raw_text.splitlines()
    indexed: list[tuple[int, str]] = list(enumerate(lines, start=1))

    # Strip optional YAML frontmatter at top of file.
    if indexed and indexed[0][1].strip() == "---":
        end_idx = None
        for i in range(1, len(indexed)):
            if indexed[i][1].strip() == "---":
                end_idx = i
                break
        if end_idx is not None:
            indexed = indexed[end_idx + 1 :]

    # Strip HTML comments while preserving original line numbers.
    cleaned: list[tuple[int, str]] = []
    in_comment = False
    for lineno, text in indexed:
        current = text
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
        cleaned.append((lineno, current))

    # Strip leading `# ...` chapter title line (first non-empty line).
    for idx, (_, text) in enumerate(cleaned):
        stripped = text.strip()
        if not stripped:
            continue
        if stripped.startswith("#"):
            cleaned.pop(idx)
        break

    return cleaned


def count_words(text: str) -> int:
    """Count whitespace-separated tokens containing at least one word char."""
    return sum(1 for tok in text.split() if WORD_TOKEN_RE.search(tok))


def split_paragraphs(body_lines: list[tuple[int, str]]) -> list[tuple[int, str]]:
    """Group non-empty lines into paragraphs with starting line number."""
    paragraphs: list[tuple[int, str]] = []
    buf: list[str] = []
    start_line: int | None = None

    for lineno, text in body_lines:
        stripped = text.strip()
        if not stripped:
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


def _first_word_key(paragraph: str) -> str | None:
    """Return normalized opening word for non-dialogue paragraphs, or None."""
    stripped = paragraph.lstrip()
    if not stripped:
        return None
    if stripped.startswith(("-", '"', "“", "‘", "'", "«", "*")):
        return None
    first_token = stripped.split(maxsplit=1)[0]
    cleaned = re.sub(r"[^\w]", "", first_token, flags=re.UNICODE).lower()
    return cleaned or None


def analyze_chapter(
    raw_text: str,
    min_words: int = 2000,
    max_words: int = 3000,
    soft_min: int = 1900,
    soft_max: int = 3200,
) -> dict:
    """Run all deterministic chapter checks and return structured results."""
    body_lines = extract_body_lines(raw_text)
    body_text = "\n".join(text for _, text in body_lines)
    word_count = count_words(body_text)
    paragraphs = split_paragraphs(body_lines)

    issues: list[Issue] = []

    # 1. Word count bounds
    if word_count < soft_min:
        issues.append(
            Issue(
                severity="FAIL",
                category="length",
                line=None,
                message=(
                    f"Chapter too short: {word_count} words "
                    f"(target {min_words}-{max_words}, hard floor {soft_min})."
                ),
            )
        )
    elif word_count < min_words:
        issues.append(
            Issue(
                severity="WARN",
                category="length",
                line=None,
                message=(
                    f"Chapter slightly short: {word_count} words "
                    f"(target {min_words}-{max_words})."
                ),
            )
        )
    elif word_count > soft_max:
        issues.append(
            Issue(
                severity="FAIL",
                category="length",
                line=None,
                message=(
                    f"Chapter too long: {word_count} words "
                    f"(target {min_words}-{max_words}, hard ceiling {soft_max})."
                ),
            )
        )
    elif word_count > max_words:
        issues.append(
            Issue(
                severity="WARN",
                category="length",
                line=None,
                message=(
                    f"Chapter slightly long: {word_count} words "
                    f"(target {min_words}-{max_words})."
                ),
            )
        )

    # 2. Mid-sentence dashes (em-dash, en-dash, spaced double-hyphen)
    dash_hits: list[tuple[int, str]] = []
    for lineno, text in body_lines:
        for match in DASH_PATTERN.finditer(text):
            dash_hits.append((lineno, match.group(0).strip() or "--"))
    if len(dash_hits) >= 2:
        for lineno, token in dash_hits:
            issues.append(
                Issue(
                    severity="FAIL",
                    category="dashes",
                    line=lineno,
                    message=f"Mid-sentence dash '{token}' found ({len(dash_hits)} total in chapter; max 0-1).",
                )
            )
    elif len(dash_hits) == 1:
        lineno, token = dash_hits[0]
        issues.append(
            Issue(
                severity="WARN",
                category="dashes",
                line=lineno,
                message=f"Mid-sentence dash '{token}' found; replace with comma, colon, or period.",
            )
        )

    # 3. Convert-ese junk (FAIL on any match)
    for phrase in CONVERT_ESE_PHRASES:
        pattern = _phrase_regex(phrase)
        for lineno, text in body_lines:
            if pattern.search(text):
                issues.append(
                    Issue(
                        severity="FAIL",
                        category="convert-ese",
                        line=lineno,
                        message=f"Convert-ese phrase detected: '{phrase}'.",
                    )
                )

    # 4. AI prose & physical clichés (WARN for 1-2 total, FAIL if >= 3)
    ai_hits: list[tuple[int, str]] = []
    for label, raw_pat in AI_CONTRAST_PATTERNS:
        pat = re.compile(raw_pat, re.IGNORECASE | re.UNICODE)
        for lineno, text in body_lines:
            if pat.search(text):
                ai_hits.append((lineno, f"staged contrast ({label})"))

    for phrase in AI_PHYSICAL_CLICHES:
        pat = _phrase_regex(phrase)
        for lineno, text in body_lines:
            if pat.search(text):
                ai_hits.append((lineno, f"physical cliché '{phrase}'"))

    if ai_hits:
        ai_severity = "FAIL" if len(ai_hits) >= 3 else "WARN"
        for lineno, desc in ai_hits:
            issues.append(
                Issue(
                    severity=ai_severity,
                    category="ai-tells",
                    line=lineno,
                    message=f"AI tell detected ({len(ai_hits)} total): {desc}.",
                )
            )

    # 5. Meaningless chapter-ending patterns in last 3 non-empty paragraphs
    tail_paragraphs = paragraphs[-3:]
    for phrase in MEANINGLESS_ENDING_PHRASES:
        pat = _phrase_regex(phrase)
        for lineno, para_text in tail_paragraphs:
            if pat.search(para_text):
                issues.append(
                    Issue(
                        severity="FAIL",
                        category="meaningless-ending",
                        line=lineno,
                        message=f"Meaningless ending cliché in closing paragraphs: '{phrase}'.",
                    )
                )

    # 6. Paragraph rhythm checks (WARN)
    for lineno, para_text in paragraphs:
        p_words = count_words(para_text)
        if p_words > 180:
            issues.append(
                Issue(
                    severity="WARN",
                    category="rhythm",
                    line=lineno,
                    message=f"Wall-of-text paragraph ({p_words} words > 180); split for readability.",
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
                        severity="WARN",
                        category="rhythm",
                        line=streak_lines[0],
                        message=(
                            f"{len(streak_lines)} consecutive paragraphs start with "
                            f"'{streak_word}' (lines {streak_lines[0]}-{streak_lines[-1]})."
                        ),
                    )
                )
            streak_word = key
            streak_lines = [lineno] if key else []

    if streak_word and len(streak_lines) >= 3:
        issues.append(
            Issue(
                severity="WARN",
                category="rhythm",
                line=streak_lines[0],
                message=(
                    f"{len(streak_lines)} consecutive paragraphs start with "
                    f"'{streak_word}' (lines {streak_lines[0]}-{streak_lines[-1]})."
                ),
            )
        )

    fail_count = sum(1 for item in issues if item.severity == "FAIL")
    warn_count = sum(1 for item in issues if item.severity == "WARN")
    status = "FAIL" if fail_count > 0 else "PASS"

    return {
        "status": status,
        "word_count": word_count,
        "paragraph_count": len(paragraphs),
        "fail_count": fail_count,
        "warn_count": warn_count,
        "issues": [asdict(item) for item in issues],
    }


def format_report(result: dict, path: Path) -> str:
    lines = [
        f"Chapter Check: {path}",
        f"Status: {result['status']} | Words: {result['word_count']} | Paragraphs: {result['paragraph_count']} | FAIL: {result['fail_count']} | WARN: {result['warn_count']}",
    ]
    for item in result["issues"]:
        loc = f"L{item['line']}" if item["line"] is not None else "GLOBAL"
        lines.append(f"  [{item['severity']}] ({item['category']}, {loc}) {item['message']}")
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Check a Vietnamese Chinese-style novel chapter for length, convert-ese, AI clichés, and meaningless endings."
    )
    parser.add_argument("chapter_path", type=Path, help="Path to the chapter markdown/text file.")
    parser.add_argument("--min-words", type=int, default=2000, help="Target minimum word count (default: 2000).")
    parser.add_argument("--max-words", type=int, default=3000, help="Target maximum word count (default: 3000).")
    parser.add_argument("--soft-min", type=int, default=1900, help="Hard floor before FAIL (default: 1900).")
    parser.add_argument("--soft-max", type=int, default=3200, help="Hard ceiling before FAIL (default: 3200).")
    parser.add_argument("--json", action="store_true", help="Print JSON output instead of text report.")
    return parser


def main(argv: Iterable[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    args = build_parser().parse_args(list(argv) if argv is not None else None)
    if not args.chapter_path.is_file():
        print(f"Error: file not found: {args.chapter_path}", file=sys.stderr)
        return 2

    raw_text = args.chapter_path.read_text(encoding="utf-8")
    result = analyze_chapter(
        raw_text,
        min_words=args.min_words,
        max_words=args.max_words,
        soft_min=args.soft_min,
        soft_max=args.soft_max,
    )

    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(format_report(result, args.chapter_path))

    return 0 if result["fail_count"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
