#!/usr/bin/env python3
"""Pure-stdlib volume exporter for chinese-novel-writer projects (EPUB 3, clean TXT, TTS-ready TXT)."""

from __future__ import annotations

import argparse
import re
import sys
import uuid
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable
from xml.sax.saxutils import escape as xml_escape

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from check_chapter import SCENE_BREAK_RE, strip_metadata  # noqa: E402
from config_loader import configure_utf8_stdout, load_chapter_config  # noqa: E402

EPUB_CSS = """body {
  font-family: Georgia, "Times New Roman", serif;
  line-height: 1.7;
  margin: 1.2em;
  color: #1f1f1f;
}
h1 {
  font-size: 1.35em;
  margin: 0.6em 0 1em 0;
  text-align: center;
}
p {
  margin: 0 0 0.85em 0;
  text-indent: 1.4em;
}
hr.scene-break {
  border: 0;
  text-align: center;
  margin: 1.4em 0;
}
hr.scene-break::after {
  content: "* * *";
  letter-spacing: 0.5em;
  color: #666;
}
"""


def parse_chapter_number(path: Path) -> int | None:
    m = re.search(r"chuong[-_]?(\d+)\.md$", path.name, re.IGNORECASE)
    return int(m.group(1)) if m else None


def extract_title_and_body(path: Path, chapter_num: int) -> tuple[str, list[str]]:
    """Return (chapter_title, cleaned_paragraphs_with_SCENE_BREAK_sentinel)."""
    raw = path.read_text(encoding="utf-8")
    title = f"Chương {chapter_num}"
    for line in raw.splitlines():
        s = line.strip()
        if s.startswith("#"):
            title = s.lstrip("#").strip()
            break

    _, body_lines = strip_metadata(raw)
    blocks: list[str] = []
    buf: list[str] = []

    for _, line in body_lines:
        stripped = line.strip()
        if not stripped:
            if buf:
                blocks.append(" ".join(buf))
                buf = []
            continue
        if SCENE_BREAK_RE.match(stripped):
            if buf:
                blocks.append(" ".join(buf))
                buf = []
            blocks.append("<<<SCENE_BREAK>>>")
            continue
        buf.append(stripped)

    if buf:
        blocks.append(" ".join(buf))
    return title, blocks


def clean_markdown_for_tts(text: str) -> str:
    """Strip inline markdown syntax so Vietnamese TTS reads smoothly."""
    out = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    out = re.sub(r"\*\*([^*]+)\*\*", r"\1", out)
    out = re.sub(r"__([^_]+)__", r"\1", out)
    out = re.sub(r"\*([^*]+)\*", r"\1", out)
    out = re.sub(r"_([^_]+)_", r"\1", out)
    out = out.replace("`", "")
    out = re.sub(r"^#+\s*", "", out)
    out = re.sub(r"\s+", " ", out).strip()
    return out


def collect_chapters(project_dir: Path, start_ch: int, end_ch: int) -> list[tuple[int, str, list[str]]]:
    chapters_dir = project_dir / "chapters"
    if not chapters_dir.is_dir():
        raise FileNotFoundError(f"Chapters directory not found: {chapters_dir}")

    found: list[tuple[int, Path]] = []
    for p in sorted(chapters_dir.glob("*.md")):
        num = parse_chapter_number(p)
        if num is not None and start_ch <= num <= end_ch:
            found.append((num, p))
    found.sort(key=lambda item: item[0])
    if not found:
        raise ValueError(f"No chapters found in range {start_ch}..{end_ch} under {chapters_dir}")

    return [(num, *extract_title_and_body(path, num)) for num, path in found]


def export_txt(chapters: list[tuple[int, str, list[str]]], out_path: Path, title: str, tts_mode: bool) -> None:
    parts: list[str] = []
    if title:
        parts.append(title)
        parts.append("")
    for _, ch_title, blocks in chapters:
        clean_title = clean_markdown_for_tts(ch_title) if tts_mode else ch_title
        parts.append(clean_title)
        parts.append("")
        for block in blocks:
            if block == "<<<SCENE_BREAK>>>":
                parts.append("" if tts_mode else "* * *")
                parts.append("")
            else:
                parts.append(clean_markdown_for_tts(block) if tts_mode else block)
                parts.append("")
        parts.append("")

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n".join(parts).strip() + "\n", encoding="utf-8")


def _render_inline_xhtml(text: str) -> str:
    """Escape XML and convert basic **bold** / *italic* markdown to HTML tags."""
    escaped = xml_escape(text)
    escaped = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", escaped)
    escaped = re.sub(r"\*([^*]+)\*", r"<em>\1</em>", escaped)
    return escaped


def export_epub(
    chapters: list[tuple[int, str, list[str]]],
    out_path: Path,
    title: str,
    author: str,
) -> None:
    book_id = f"urn:uuid:{uuid.uuid4()}"
    modified = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    safe_title = xml_escape(title or "Tiểu thuyết")
    safe_author = xml_escape(author or "Tác giả")

    manifest_items = [
        '<item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>',
        '<item id="ncx" href="toc.ncx" media-type="application/x-dtbncx+xml"/>',
        '<item id="css" href="style.css" media-type="text/css"/>',
    ]
    spine_items: list[str] = []
    nav_links: list[str] = []
    ncx_points: list[str] = []
    chapter_files: list[tuple[str, str]] = []

    for idx, (num, ch_title, blocks) in enumerate(chapters, start=1):
        fname = f"ch{num:04d}.xhtml"
        item_id = f"ch{num:04d}"
        manifest_items.append(f'<item id="{item_id}" href="{fname}" media-type="application/xhtml+xml"/>')
        spine_items.append(f'<itemref idref="{item_id}"/>')
        esc_title = xml_escape(ch_title)
        nav_links.append(f'      <li><a href="{fname}">{esc_title}</a></li>')
        ncx_points.append(
            f'    <navPoint id="navPoint-{idx}" playOrder="{idx}">\n'
            f'      <navLabel><text>{esc_title}</text></navLabel>\n'
            f'      <content src="{fname}"/>\n'
            f'    </navPoint>'
        )

        body_html = [f"  <h1>{esc_title}</h1>"]
        for block in blocks:
            if block == "<<<SCENE_BREAK>>>":
                body_html.append('  <hr class="scene-break"/>')
            else:
                body_html.append(f"  <p>{_render_inline_xhtml(block)}</p>")

        xhtml = (
            '<?xml version="1.0" encoding="utf-8"?>\n'
            '<!DOCTYPE html>\n'
            '<html xmlns="http://www.w3.org/1999/xhtml" xml:lang="vi" lang="vi">\n'
            "<head>\n"
            f"  <title>{esc_title}</title>\n"
            '  <link rel="stylesheet" type="text/css" href="style.css"/>\n'
            "</head>\n"
            "<body>\n"
            + "\n".join(body_html)
            + "\n</body>\n</html>\n"
        )
        chapter_files.append((fname, xhtml))

    container_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">\n'
        "  <rootfiles>\n"
        '    <rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/>\n'
        "  </rootfiles>\n"
        "</container>\n"
    )

    content_opf = (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<package xmlns="http://www.idpf.org/2007/opf" unique-identifier="bookid" version="3.0">\n'
        '  <metadata xmlns:dc="http://purl.org/dc/elements/1.1/">\n'
        f'    <dc:identifier id="bookid">{book_id}</dc:identifier>\n'
        f"    <dc:title>{safe_title}</dc:title>\n"
        f"    <dc:creator>{safe_author}</dc:creator>\n"
        "    <dc:language>vi</dc:language>\n"
        f'    <meta property="dcterms:modified">{modified}</meta>\n'
        "  </metadata>\n"
        "  <manifest>\n    "
        + "\n    ".join(manifest_items)
        + "\n  </manifest>\n"
        '  <spine toc="ncx">\n    '
        + "\n    ".join(spine_items)
        + "\n  </spine>\n"
        "</package>\n"
    )

    nav_xhtml = (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        "<!DOCTYPE html>\n"
        '<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" xml:lang="vi" lang="vi">\n'
        "<head>\n"
        f"  <title>Mục lục - {safe_title}</title>\n"
        '  <link rel="stylesheet" type="text/css" href="style.css"/>\n'
        "</head>\n"
        "<body>\n"
        '  <nav epub:type="toc" id="toc">\n'
        "    <h1>Mục lục</h1>\n"
        "    <ol>\n"
        + "\n".join(nav_links)
        + "\n    </ol>\n"
        "  </nav>\n"
        "</body>\n</html>\n"
    )

    toc_ncx = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<ncx xmlns="http://www.daisy.org/z3986/2005/ncx/" version="2005-1">\n'
        "  <head>\n"
        f'    <meta name="dtb:uid" content="{book_id}"/>\n'
        '    <meta name="dtb:depth" content="1"/>\n'
        '    <meta name="dtb:totalPageCount" content="0"/>\n'
        '    <meta name="dtb:maxPageNumber" content="0"/>\n'
        "  </head>\n"
        f"  <docTitle><text>{safe_title}</text></docTitle>\n"
        "  <navMap>\n"
        + "\n".join(ncx_points)
        + "\n  </navMap>\n"
        "</ncx>\n"
    )

    out_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out_path, "w") as zf:
        # EPUB spec requires mimetype to be the first entry and stored uncompressed.
        zf.writestr("mimetype", "application/epub+zip", compress_type=zipfile.ZIP_STORED)
        zf.writestr("META-INF/container.xml", container_xml, compress_type=zipfile.ZIP_DEFLATED)
        zf.writestr("OEBPS/style.css", EPUB_CSS, compress_type=zipfile.ZIP_DEFLATED)
        zf.writestr("OEBPS/content.opf", content_opf, compress_type=zipfile.ZIP_DEFLATED)
        zf.writestr("OEBPS/nav.xhtml", nav_xhtml, compress_type=zipfile.ZIP_DEFLATED)
        zf.writestr("OEBPS/toc.ncx", toc_ncx, compress_type=zipfile.ZIP_DEFLATED)
        for fname, xhtml in chapter_files:
            zf.writestr(f"OEBPS/{fname}", xhtml, compress_type=zipfile.ZIP_DEFLATED)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Export novel chapters into reader-ready EPUB 3, clean TXT, or TTS-ready TXT."
    )
    parser.add_argument("project_dir", type=Path, help="Path to the novel project directory.")
    parser.add_argument("--format", choices=("epub", "txt", "tts"), required=True, help="Output format.")
    parser.add_argument("--from", dest="start_ch", type=int, default=1, help="Start chapter number (default: 1).")
    parser.add_argument("--to", dest="end_ch", type=int, default=9999, help="End chapter number (default: 9999).")
    parser.add_argument("--title", type=str, default="", help="Book title override (default: novel.config.json or folder name).")
    parser.add_argument("--author", type=str, default="", help="Author override (default: novel.config.json).")
    parser.add_argument("--out", type=Path, default=None, help="Output file path (default: <project_dir>/dist/<slug>.<ext>).")
    return parser


def main(argv: Iterable[str] | None = None) -> int:
    configure_utf8_stdout()
    args = build_parser().parse_args(list(argv) if argv is not None else None)
    try:
        cfg = load_chapter_config(anchor=args.project_dir)
        chapters = collect_chapters(args.project_dir, args.start_ch, args.end_ch)
    except (FileNotFoundError, ValueError) as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        return 1

    book_title = args.title or cfg.title or args.project_dir.resolve().name
    book_author = args.author or cfg.author or "Tác giả"
    ext = "epub" if args.format == "epub" else ("tts.txt" if args.format == "tts" else "txt")
    out_path = args.out or (args.project_dir / "dist" / f"{args.project_dir.resolve().name}.{ext}")

    if args.format == "epub":
        export_epub(chapters, out_path, book_title, book_author)
    else:
        export_txt(chapters, out_path, book_title, tts_mode=(args.format == "tts"))

    print(f"Exported {len(chapters)} chapter(s) [{args.format}] -> {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
