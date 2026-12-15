#!/usr/bin/env python3
"""Package chinese-novel-writer into a lean 6-file, LF-clean ZIP for Gemini Web Skills/Tasks."""

from __future__ import annotations

import argparse
import sys
import zipfile
from pathlib import Path
from typing import Iterable

REPO_ROOT = Path(__file__).resolve().parent.parent
MAX_GEMINI_FILES = 10

RUNTIME_FILES: tuple[str, ...] = (
    "SKILL.md",
    "references/craft-and-templates.md",
    "scripts/build_context.py",
    "scripts/check_chapter.py",
    "scripts/check_project.py",
    "scripts/export_book.py",
)


def package_zip(repo_root: Path = REPO_ROOT, out_path: Path | None = None) -> Path:
    if len(RUNTIME_FILES) > MAX_GEMINI_FILES:
        raise ValueError(f"Runtime file count ({len(RUNTIME_FILES)}) exceeds Gemini Web limit ({MAX_GEMINI_FILES}).")

    target = out_path or (repo_root / "dist" / "chinese-novel-writer-gemini.zip")
    target.parent.mkdir(parents=True, exist_ok=True)

    with zipfile.ZipFile(target, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for rel in RUNTIME_FILES:
            src = repo_root / rel
            if not src.is_file():
                raise FileNotFoundError(f"Required runtime file missing: {src}")
            lf_bytes = src.read_bytes().replace(b"\r\n", b"\n").replace(b"\r", b"\n")

            info = zipfile.ZipInfo(rel)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.create_system = 3
            mode = 0o755 if rel.endswith(".py") else 0o644
            info.external_attr = (mode & 0xFFFF) << 16
            zf.writestr(info, lf_bytes)

    with zipfile.ZipFile(target, "r") as zf:
        names = zf.namelist()
        if "SKILL.md" not in names or len(names) > MAX_GEMINI_FILES:
            raise RuntimeError(f"Invalid Gemini ZIP structure: {names}")
        for name in names:
            if b"\r\n" in zf.read(name):
                raise RuntimeError(f"CRLF detected inside packaged file: {name}")

    return target


def main(argv: Iterable[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    p = argparse.ArgumentParser(description="Build 6-file LF-clean Gemini Web Skill ZIP.")
    p.add_argument("--out", type=Path, default=None)
    args = p.parse_args(list(argv) if argv is not None else None)
    out = package_zip(REPO_ROOT, args.out)
    print(f"Built Gemini Web Skill ZIP ({len(RUNTIME_FILES)} files, LF-clean, {out.stat().st_size:,} B): {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
