#!/usr/bin/env python3
"""Shared configuration and length-profile loader for chinese-novel-writer scripts."""

from __future__ import annotations

import json
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

DEFAULT_PROFILE = "dai-chuong"

PROFILES: dict[str, dict[str, Any]] = {
    "standard": {
        "name": "standard",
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
        "name": "dai-chuong",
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
        "name": "sieu-dai",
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

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def configure_utf8_stdout() -> None:
    """Prevent UnicodeEncodeError when printing Vietnamese text on Windows consoles."""
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8", errors="replace")
            except Exception:
                pass


def find_config_path(anchor: Path | None) -> Path | None:
    """Locate novel.config.json near a project directory or chapter file."""
    if anchor is None:
        return None
    resolved = anchor.resolve()
    candidates: list[Path] = []
    if resolved.is_dir():
        candidates.append(resolved / "novel.config.json")
    else:
        candidates.append(resolved.parent / "novel.config.json")
        candidates.append(resolved.parent.parent / "novel.config.json")
    for cand in candidates:
        if cand.is_file():
            return cand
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
    """Load effective chapter config: built-in profile -> novel.config.json -> CLI overrides."""
    raw_cfg: dict[str, Any] = {}
    cfg_file = config_path if config_path is not None else find_config_path(anchor)
    source = "default"

    if cfg_file is not None and cfg_file.is_file():
        raw_cfg = json.loads(cfg_file.read_text(encoding="utf-8"))
        source = str(cfg_file)

    chosen_profile = profile or raw_cfg.get("profile") or DEFAULT_PROFILE
    if chosen_profile not in PROFILES:
        valid = ", ".join(sorted(PROFILES))
        raise ValueError(f"Unknown profile '{chosen_profile}'. Valid profiles: {valid}")

    base = dict(PROFILES[chosen_profile])

    def _pick(cli_val: int | None, cfg_key: str, default_val: int) -> int:
        if cli_val is not None:
            return cli_val
        val = raw_cfg.get(cfg_key)
        return int(val) if val is not None else default_val

    target_min = _pick(min_words, "target_min", base["target_min"])
    target_max = _pick(max_words, "target_max", base["target_max"])
    hard_floor = _pick(soft_min, "hard_floor", base["hard_floor"])
    hard_ceiling = _pick(soft_max, "hard_ceiling", base["hard_ceiling"])
    min_scene_breaks = _pick(None, "min_scene_breaks", base["min_scene_breaks"])
    max_scene_words = _pick(None, "max_scene_words", base["max_scene_words"])

    # Keep hard bounds consistent if user overrode only min/max via CLI
    if min_words is not None and soft_min is None and hard_floor > target_min:
        hard_floor = max(100, int(target_min * 0.92))
    if max_words is not None and soft_max is None and hard_ceiling < target_max:
        hard_ceiling = int(target_max * 1.1)

    return ChapterConfig(
        profile=chosen_profile,
        label=str(raw_cfg.get("label") or base["label"]),
        target_min=target_min,
        target_max=target_max,
        hard_floor=hard_floor,
        hard_ceiling=hard_ceiling,
        scenes=str(raw_cfg.get("scenes") or base["scenes"]),
        scene_budget=str(raw_cfg.get("scene_budget") or base["scene_budget"]),
        min_scene_breaks=min_scene_breaks,
        max_scene_words=max_scene_words,
        draft_passes=int(raw_cfg.get("draft_passes") or base["draft_passes"]),
        title=str(raw_cfg.get("title") or ""),
        author=str(raw_cfg.get("author") or ""),
        config_source=source,
    )
