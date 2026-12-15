---
name: chinese-novel-writer
description: Use when writing, continuing, or revising Vietnamese Chinese-style novels (tiểu thuyết Trung, tiên hiệp, huyền huyễn, cổ đại, cung đấu, đô thị, ngôn tình, vô hạn lưu) chapter by chapter, when chapters feel too short or padded, endings turn generic or meaningless, or prose slips into văn convert and AI clichés.
---

# Chinese Novel Writer (Tiểu thuyết Trung tiếng Việt)

Write Vietnamese Chinese-style novels one chapter at a time (1 to 200+ chapters) with **Đại Chương (3,500-5,000 words)** as default, causal scenes, state-changing endings, zero convert-ese/AI tells, and compact non-repeating context. Fully self-contained (zero external sub-skill dependencies).

**Violating the letter of the chapter contract is violating its spirit.** Never estimate word counts by eye when a VM is available, never single-shot summarize a 4,000-word chapter, never pad with scenery (*thủy chữ*), and never end on empty reflection or a scenic walk-away.

## Operating Modes & Compact Context

Read [references/craft-and-templates.md](references/craft-and-templates.md) for templates, register rules, decompression craft, and the 10-rule Vietnamese Humanizer Pass.

- **Workspace / Gemini Web Tasks VM:** Use the unified progressive layout (`novel.config.json`, `bible/`, `continuity.md`, `context-snapshot.md`, `arcs/arc-NN.md`, `chapters/chuong-NNN.md`; add `master-outline.md` and `continuity-archive.md` past Ch. 30). Adopt uploaded files/ZIPs into the Task workspace before running scripts.
- **Anti-Repetition Context Saving:**
  - *Same thread (`--mode delta`):* Only inject Chapter N beat, due foreshadowing, and lines changed since `context-snapshot.md` (~250-400 words). Never repeat `world-rules.md`, old cast, or previous chapter prose already in chat history.
  - *New thread / Scheduled Task (`--mode resume`, default):* Inject `context-snapshot.md` (<=700 words) + Chapter N beat + last 6 paragraphs of Chapter N-1 (capped <=1,100 words total).
  - *After every chapter:* Refresh `context-snapshot.md` via `--save-snapshot`.
- **Chat Fallback (no VM):** Follow the same contract and append a compact **Save Card (~200 words)** at the bottom only when needed to resume in a fresh chat without repeating lore.
- **Scheduled Tasks (Chế độ định kỳ):** Write **exactly 1 chapter per run** (never batch multiple chapters), fix all `check_chapter.py` failures silently inside the VM, refresh `context-snapshot.md`, export `.epub`/`.tts.txt` if requested or at Arc end, and finish with a 4-line status summary.

## Chapter Output Contract

| Profile (`novel.config.json`) | Target Words | Hard Bounds | Scenes (`* * *`) | Passes |
|---|---|---|---|---|
| `dai-chuong` *(default)* | **3,500-5,000** (ideal 4,000-4,600) | 3,200-5,500 | 4-5 (~850-1,100w) | **2 passes** |
| `standard` | 2,000-3,000 (ideal 2,300-2,700) | 1,900-3,200 | 2-3 (~800-1,000w) | 1 pass |
| `sieu-dai` | 5,000-6,500 (ideal 5,400-6,000) | 4,600-7,200 | 5-6 (~900-1,200w) | **2 passes** |

- **2-Pass Scene Drafting (`dai-chuong` / `sieu-dai`):** Pass 1 writes Scenes 1-2 (~2,000w) into `chapters/chuong-NNN.md`; Pass 2 appends Scenes 3-5 (~2,200w) and smooths `* * *` transitions. Never pad with weather or lore dumps; expand via dialogue subtext and tactical friction.
- **Causal Structure & Opening:** Link scenes with **Nhưng / Cho nên**. Enter late, leave early. Chương 1 must drop into active pressure within 500 words. One POV per scene (switch only across `* * *`). Every chapter requires a concrete **state shift**.
- **Two-Tier Ending Contract:**
  - *Chapter ending (rotate across chapters; no 3 identical in a row):* (1) Irreversible action, (2) Information reveal/flip, (3) Causal incident from this chapter, or (4) Pressured dialogue turn. **Forbidden:** AI moralizing summaries (*"mọi thứ chỉ mới bắt đầu"*), sleep/day-end fadeouts, quiet walk-aways/cleanups, and uncaused fake cliffhangers.
  - *Arc / Novel ending:* Audit `Bảng theo dõi phục bút` in `continuity.md`; pay off or hand off every open arc thread (no *lạn vĩ*).

## 6-Step Workflow (use `python3` in Linux/Gemini VM, `python` on Windows)

1. **Load Compact Context:**
   ```bash
   python3 <skill_dir>/scripts/build_context.py <project_dir> --mode delta   # same thread
   python3 <skill_dir>/scripts/build_context.py <project_dir> --mode resume  # new thread / scheduled
   ```
2. **Lock Beats:** Set 4-5 causal scenes, per-scene word budget, POV, `xưng hô`, state shift, and ending form before drafting.
3. **Draft Prose (2 passes for `dai-chuong` / `sieu-dai`):** Apply genre register, anti-AI naming, decompression, and anti-convert rules from [references/craft-and-templates.md](references/craft-and-templates.md) (author sample overrides defaults).
4. **Verify & Humanize Silently in VM:**
   ```bash
   python3 <skill_dir>/scripts/check_chapter.py chapters/chuong-NNN.md
   ```
   Fix every `FAIL` and inspect telemetry (`dialogue ratio 15-72%`, `* * *` scene balance, cadence monotony, mobile paragraphs). Run the built-in 10-rule Vietnamese Humanizer Pass, then re-run `check_chapter.py` until `PASS`.
5. **Update State & Save Compact Snapshot:** Update `continuity.md`, `bible/mc-sheet.md`, and `bible/characters.md` (tag dead characters `[Đã chết] (Chết tại Ch. N)`), then save the <=700-word snapshot:
   ```bash
   python3 <skill_dir>/scripts/build_context.py <project_dir> --save-snapshot
   ```
6. **Milestone Audit (every 10 chapters / Arc end) & On-Demand Export:**
   ```bash
   python3 <skill_dir>/scripts/check_project.py <project_dir>          # fast recent-10 term scan + full deceased/gap check
   python3 <skill_dir>/scripts/check_project.py <project_dir> --all    # full-book term scan at Volume end
   python3 <skill_dir>/scripts/export_book.py <project_dir> --format epub   # epub | txt | tts
   ```
   Present ONLY clean final prose (no raw script logs or chatbot residue). Pause for user review in interactive runs; stop cleanly after 1 chapter in scheduled runs.

## Red Flags: STOP and Fix Before Delivering

- Drafting a 4,000+ word chapter in one rushed pass, padding weather/lore (*thủy chữ*), or failing `check_chapter.py`
- Repeating full `world-rules.md` or 20+ lines of previous prose inside the same thread instead of `--mode delta`
- Quiet cleanup/walk-away/sleep endings, moralizing AI closers, mid-sentence em-dashes, convert-ese, stock physical clichés, or 3+ identical endings in a row
- Delivering raw terminal logs, batch-writing multiple unreviewed chapters, or skipping `--save-snapshot`
