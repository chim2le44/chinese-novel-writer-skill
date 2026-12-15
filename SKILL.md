---
name: chinese-novel-writer
description: Use when writing, continuing, or revising Vietnamese Chinese-style novels (tiểu thuyết Trung, tiên hiệp, huyền huyễn, cổ đại, cung đấu, đô thị, ngôn tình, vô hạn lưu) chapter by chapter, when chapters feel too short or padded, endings turn generic or meaningless, or prose slips into văn convert and AI clichés.
---

# Chinese Novel Writer (Tiểu thuyết Trung tiếng Việt)

Write Vietnamese Chinese-style novels one chapter at a time (from short arcs to 200+ chapter serialized epics) with configurable chapter length (default: **Đại Chương 3,500-5,000 words**), causal multi-scene pacing, state-changing endings, clean Vietnamese prose, and unbroken continuity. This skill is 100% self-contained and requires no external sub-skills.

**Violating the letter of the chapter contract is violating its spirit.** Never estimate word counts by eye when a VM or script is available, never single-shot summarize a 4,000-word chapter into a short sketch, never pad with scenery (*thủy chữ*), and never end on empty reflection or a scenic walk-away.

## When to Use

- Serialized or arc-based Chinese-style fiction in Vietnamese: *tiên hiệp, huyền huyễn, cổ đại, cung đấu, quyền mưu, đô thị tu tiên, ngôn tình, vô hạn lưu* (short arcs and 100-200+ chapter epics).
- Revising or humanizing existing Vietnamese web novel chapters that suffer from *văn convert*, AI prose patterns, short or padded pacing, or weak endings.
- Running interactive or scheduled chapter-writing tasks in Gemini Web Tasks (*Nhiệm vụ*) or local coding agents.
- Do not use for general Western or modern Vietnamese literary fiction without Chinese genre tropes, or for unreviewed multi-chapter batch dumps.

## Operating Modes & Unified Progressive Layout

- **Workspace Project Mode (Local IDE or Gemini Web Tasks VM):** Use ONE unified progressive folder layout from [references/project-templates.md](references/project-templates.md):
  - *Start lean (Ch. 1-30):* `novel.config.json`, `bible/world-rules.md`, `bible/mc-sheet.md`, `bible/characters.md`, `continuity.md`, `arcs/arc-01.md`, `chapters/chuong-NNN.md`.
  - *Scale seamlessly (Ch. 30-200+):* Add `master-outline.md` (4-5 volume roadmap) and `continuity-archive.md` (archived arc summaries + `Đã thu hoạch` foreshadowing rows) without migrating earlier files.
  - All scripts remain backward-compatible with legacy `story-bible.md` / `outline.md` projects.
- **Gemini Web Tasks (*Nhiệm vụ*) Execution Rules:**
  - *Uploaded files:* If the user uploaded existing chapters, bible files, or a novel `.zip` into the Task thread, unpack/adopt them into the Task workspace before running `build_context.py`.
  - *Silent VM verification:* Write Pass 1 and Pass 2 to `chapters/chuong-NNN.md`, run `check_chapter.py`, and fix all `FAIL` items silently inside the cloud VM. Return ONLY the clean finished chapter prose (plus downloadable files when requested), never raw script stderr/debug dumps.
  - *Scheduled / Autonomous Runs (Chế độ định kỳ):* When triggered on a recurring schedule with no user present to approve, write **exactly 1 chapter per run** (never batch multiple chapters), ensure `check_chapter.py` returns `PASS`, update `continuity.md` and `bible/mc-sheet.md`, export updated `.epub` or `.tts.txt` if requested or at Arc end, and end with a 4-line status note (word count, ending form used, key state shift, next chapter hook).
- **Chat Fallback Mode (no workspace/VM):** Enforce the exact same length profile, scene-by-scene expansion, ending contract, and Vietnamese Humanizer pass. If a VM is available without a project folder, write the draft to `/tmp/chuong-draft.md` and run `check_chapter.py` before replying. Append a compact `Trạng thái cuối chương` block only when tracking across turns.

### Quick Commands in Tasks

| User Intent | Action Pipeline |
|---|---|
| *"Khởi tạo truyện mới..."* | Scaffold starter files from `references/project-templates.md` + `novel.config.json` (default `dai-chuong`), propose Arc 1 outline, wait for confirmation before Ch. 1. |
| *"Viết tiếp chương sau"* | Run `build_context.py` -> lock 4-5 scenes -> 2-pass draft -> `check_chapter.py` -> Vietnamese Humanizer pass -> re-check -> update `continuity.md` & `mc-sheet.md`. |
| *"Kiểm toán dự án"* | Run `check_project.py <project_dir>` and report stale foreshadowing, terminology drift, deceased-character leaks, or ending monotony. |
| *"Xuất EPUB / TXT / TTS..."* | Run `export_book.py <project_dir> --format epub|txt|tts` and provide the generated file as a deliverable. |

## Chapter Output Contract

### 1. Length Profiles & Anti-Thủy-Chữ Drafting

Configure per project via `novel.config.json` (or CLI `--profile`):

| Profile | Target Words | Hard Bounds | Scenes (`* * *`) | Drafting Passes |
|---|---|---|---|---|
| `dai-chuong` *(default)* | **3,500-5,000** (sweet spot 4,000-4,600) | 3,200-5,500 | 4-5 scenes (~850-1,100w each) | **2 passes** |
| `standard` | 2,000-3,000 (sweet spot 2,300-2,700) | 1,900-3,200 | 2-3 scenes (~800-1,000w each) | 1 pass |
| `sieu-dai` | 5,000-6,500 (sweet spot 5,400-6,000) | 4,600-7,200 | 5-6 scenes (~900-1,200w each) | **2 passes** |

- **2-Pass Scene-by-Scene Expansion (mandatory for `dai-chuong` and `sieu-dai`):** Never try to draft 4,000-6,000 words in one rushed pass (LLMs compress middle beats and stall around 2,500 words). Instead:
  - *Pass 1:* Draft Scenes 1-2 (~1,900-2,300 words) directly into `chapters/chuong-NNN.md`, playing out real-time dialogue, tactical friction, and sensory stakes with zero time-compression summaries.
  - *Pass 2:* Append Scenes 3-5 (~2,000-2,500 words) to the same file, executing the climax turn and concrete chapter ending, then smooth `* * *` scene transitions.
- **Under target:** Deepen an existing scene's pushback, dialogue subtext, tactical counter, or resource cost (see decompression guide in [references/prose-and-anti-patterns.md](references/prose-and-anti-patterns.md)). Never pad with weather, moonlight, or lore dumps.
- **Over hard ceiling:** Split cleanly at a turning beat and carry the remainder into the next chapter.

### 2. Causal Scene Structure & Macro Pacing

- Link scenes with **Nhưng** / **Cho nên** (friction and consequence), never loose *rồi sau đó* sequences.
- Enter late, leave early. Cut routine travel, waking up, and post-victory recaps.
- **Chương 1 opening rule:** Drop the reader into an active pressure, threat, or dilemma within the first 500 words. Never open with continent history, cultivation-realm lectures, or a morning routine.
- **POV discipline:** Keep one POV per scene. In multi-POV novels, switch POV only across a `* * *` scene break, never head-hop mid-scene.
- **Macro pacing:** Alternate pressure types across chapters (*Chiến đấu*, *Đấu trí*, *Tài nguyên*, *Quan hệ*) and rotate ending forms so no 3 consecutive chapters share the same ending type and no 4 consecutive chapters share the same pressure type. Every chapter still requires at least one concrete **state shift**.

### 3. Two-Tier Ending Contract

**Chapter ending (pick exactly one state-changing form, rotating across chapters):**

1. **Irreversible action:** A choice executed on the spot whose consequence cannot be undone.
2. **Information reveal or flip:** A concrete detail, proof, or motive exposed that recontextualizes the chapter.
3. **Causal incident:** An immediate danger or complication triggered directly by events inside this chapter.
4. **Pressured dialogue turn:** A sharp line or ultimatum forcing a dilemma at the opening of the next chapter.

**Forbidden chapter endings:** Moralizing AI summaries (*"Bánh xe vận mệnh..."*, *"Mọi thứ chỉ mới bắt đầu..."*), sleep or day-end fadeouts, quiet walk-aways or tidy cleanups with zero forward pull, and uncaused fake cliffhangers (*"một bóng đen lướt qua"*).

**Arc or novel ending:** Audit `Bảng theo dõi phục bút` in `continuity.md`. Every open thread belonging to the closing arc must be paid off, transformed, or explicitly handed off to the next arc with clear narrative cause, with no *lạn vĩ*.

## Mandatory Chapter Workflow

Execute these steps in order for every chapter (use `python3` in Linux/Gemini VM sandboxes; use `python` on Windows):

1. **Compile Context Briefing:** Run one command instead of manually hunting across 6 files:
   ```bash
   python3 <skill_dir>/scripts/build_context.py <project_dir>
   ```
   This automatically packs `novel.config.json`, `bible/world-rules.md`, `bible/mc-sheet.md`, ONLY the `Đang hoạt động` section of `bible/characters.md`, active `continuity.md` + priority foreshadowing nudges (due or aged >= 20 chapters), the exact beat for Chapter N, and the last 25 lines of Chapter N-1. Before Chương 1, scaffold starter files from [references/project-templates.md](references/project-templates.md).
2. **Lock Scene Beats:** Define 4-5 causal scenes (2-3 for `standard`) with word budget per scene, POV, pressure type, concrete state shift, `xưng hô` pairs, and the exact chapter ending form before drafting prose.
3. **Draft Prose (2-Pass Scene-by-Scene for `dai-chuong` / `sieu-dai`):** Follow genre register, `xưng hô` hierarchy, anti-AI naming, and anti-convert rules in [references/prose-and-anti-patterns.md](references/prose-and-anti-patterns.md). If the user supplies a writing sample, match its sentence rhythm, diction, and punctuation above all default rules.
4. **Run Mechanical & Anti-Thủy-Chữ Check:**
   ```bash
   python3 <skill_dir>/scripts/check_chapter.py chapters/chuong-NNN.md
   ```
   Fix every `FAIL` (length bounds, mid-sentence dashes, hard convert-ese, excessive clichés, forbidden endings) and review `WARN` telemetry (dialogue ratio, `* * *` scene balance, mobile paragraphs >100w / dumps >180w, cadence monotony, repeated paragraph openers).
5. **Run Built-in Vietnamese Humanizer Pass:** Apply all 10 Vietnamese Humanizer rules directly from [references/prose-and-anti-patterns.md](references/prose-and-anti-patterns.md). Strip staged contrasts (*không phải X mà là Y*), one-line thematic closers, forced triads, mid-sentence dashes, convert-ese leftovers, exposition dumps, and stock physical clichés while preserving character voice and plot facts. Re-run `check_chapter.py` after final edits until `PASS`.
6. **Update Continuity:** Update `continuity.md`, `bible/mc-sheet.md`, and `bible/characters.md` (tagging dead characters `[Đã chết]` with death chapter).
7. **Milestone Audit & Deliverable Export (every 10 chapters, Arc end, or on request):**
   ```bash
   python3 <skill_dir>/scripts/check_project.py <project_dir>
   python3 <skill_dir>/scripts/export_book.py <project_dir> --format epub
   ```
   Resolve stale foreshadowing (>30 chapters), terminology drift, deceased-character leaks, or ending-rotation monotony; compress the closed arc into 5-8 lines in `continuity.md` and archive closed details to `continuity-archive.md`. Present the finished chapter cleanly without chatbot residue or raw script logs. In interactive sessions, wait for user feedback before starting the next chapter; in scheduled runs, stop cleanly after finishing 1 chapter.

## Gotchas and Common Rationalizations

| Excuse | Reality |
|---|---|
| "I can draft a 4,500-word Đại Chương in one single pass." | Single-shot generation compresses middle scenes and stalls near 2,500 words or pads fluff. Draft in 2 sequential passes (Scenes 1-2, then Scenes 3-5). |
| "User asked for gọn lẹ, so ~1,800 words is better." | "Gọn" means zero filler, not a compressed sketch. Hit the active profile target through real conflict beats and dialogue subtext. |
| "Add two paragraphs of moonlight or lore to reach 4,000 words." | Scenery or lore padding is *thủy chữ* and triggers low dialogue ratio / dump warnings. Decompress tactical pushback and character friction instead. |
| "Ending on a quiet cleanup or walk away feels natural." | Quiet fadeouts kill serial momentum. End on an irreversible action, reveal, causal incident, or pressured dialogue line. |
| "The draft feels long enough; skip `check_chapter.py`." | Eye estimates consistently miss by 400-800 words and overlook convert-ese or cadence monotony. Always run the script inside the VM. |
| "It's a scheduled run, let me write 3 chapters at once to be helpful." | Unreviewed multi-chapter batch dumps compound continuity drift. Write exactly 1 verified chapter per scheduled run. |
| "Ship fast now and fix continuity or length next chapter." | Unverified drafts leave broken injuries, terminology drift, and pacing debt. Fix before delivery. |

## Red Flags: STOP and Fix Before Delivering

- Chapter outside active profile bounds or failing `check_chapter.py`
- Writing a 3,500+ word chapter in one unbroken blob (missing `* * *` scene turns or `< 15%` dialogue without solo-survival justification)
- Chương 1 opening with world history, realm lectures, or a morning wake-up instead of active pressure
- Ending with peaceful walk-aways, tidy cleanups, sleep fadeouts, or moralizing summaries (*"mọi thứ chỉ mới bắt đầu"*)
- Long lore exposition dumped right after an artifact or technique activates, or mid-scene POV head-hopping
- Mid-sentence em-dashes/en-dashes, hard convert-ese, repeated stock physical clichés, terminology drift, raw script logs in reply, or 3+ consecutive identical chapter endings
