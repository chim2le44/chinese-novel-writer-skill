---
name: chinese-novel-writer
description: Use when writing, continuing, or revising Vietnamese Chinese-style novels (tiểu thuyết Trung, tiên hiệp, huyền huyễn, cổ đại, đô thị, ngôn tình) chapter by chapter, when chapters drift too short or padded, endings turn generic or meaningless, or prose slips into văn convert and AI clichés.
---

# Chinese Novel Writer (Tiểu thuyết Trung tiếng Việt)

Write Vietnamese Chinese-style novels one chapter at a time with controlled length (2,000–3,000 words), causal scenes, state-changing endings, clean Vietnamese prose, and unbroken continuity.

**Violating the letter of the chapter contract is violating its spirit.** Never estimate word counts by eye, never ship an unverified draft to "keep momentum," and never end a chapter on empty reflection or a scenic walk-away.

## When to Use / When Not to Use

- **Use for:** Serialized or arc-based Chinese-style fiction in Vietnamese (*tiên hiệp, huyền huyễn, cổ đại, cung đấu, quyền mưu, đô thị tu tiên, ngôn tình, vô hạn lưu*).
- **Do not use for:** General Western/Vietnamese literary fiction without Chinese genre tropes (use `fiction-writing` instead), or unreviewed multi-chapter batch dumps.

## Operating Modes

- **Workspace Project Mode (default when a project directory exists):** Maintain `story-bible.md`, `outline.md`, `continuity.md` (with `Bảng theo dõi phục bút`), and `chapters/chuong-NNN.md` using [references/story-templates.md](references/story-templates.md).
- **Chat Fallback Mode (no workspace):** Enforce the exact same chapter contract, scene structure, ending rules, and humanizer pass in chat; append a short `Trạng thái cuối chương` block at the end only when continuity tracking is needed across turns.

## Chapter Output Contract

1. **Length (2,000–3,000 Vietnamese words; hard floor 1,900, ceiling 3,200):**
   - Budget 3 scenes of ~700–1,000 words each (or 2 deep scenes of ~1,100–1,400 words) before drafting so the chapter naturally lands around 2,300–2,700 words.
   - Verify exact count with `python scripts/check_chapter.py` whenever working with files.
   - **Under 2,000 words:** Deepen an existing conflict beat with tactical pushback, dialogue subtext, sensory grounding, or resource cost. Never pad with weather/scenery filler ("thủy chữ") or exposition dumps.
   - **Over 3,200 words:** Split cleanly at a turning beat and move the remainder to the next chapter.

2. **Causal Scene Structure (2–3 scenes per chapter):**
   - Link scenes with *Nhưng / Cho nên* (cause and friction), never loose *rồi sau đó* sequences.
   - Enter late, leave early. Skip routine travel, waking up, and post-victory summaries.
   - Deliver at least **one concrete state shift** per chapter: an item/resource gained or lost, a relationship or `xưng hô` shift, a secret exposed, or a tactical victory/setback with real cost.

3. **Two-Tier Ending Contract:**
   - **Chapter ending (pick exactly one state-changing form):**
     1. *Irreversible action:* A choice executed on the spot whose consequence cannot be undone.
     2. *Information reveal / flip:* A concrete detail, proof, or motive exposed that recontextualizes the chapter.
     3. *Causal incident:* An immediate danger or complication triggered directly by what happened inside this chapter.
     4. *Pressured dialogue turn:* A sharp line or ultimatum forcing a dilemma at the start of the next chapter.
   - **Forbidden chapter endings:** Moralizing AI summaries (*"Bánh xe vận mệnh..."*, *"Mọi thứ chỉ mới bắt đầu..."*), sleep/day-end fadeouts, quiet walk-aways or tidy cleanups with zero forward pull, and uncaused fake cliffhangers (*"một bóng đen lướt qua"*).
   - **Arc / Novel ending:** Audit `Bảng theo dõi phục bút` in `continuity.md`. Every open thread belonging to the closing arc must be paid off, transformed, or explicitly handed off to the next arc with clear narrative cause, with no *lạn vĩ*.

## Mandatory Chapter Workflow

Execute these steps in order for every chapter:

1. **Load State:** Read `story-bible.md`, `continuity.md`, `outline.md`, and the last 20 lines of the previous chapter (or scaffold them from [references/story-templates.md](references/story-templates.md) before Chương 1).
2. **Lock Chapter Beats:** Define 2–3 causal scenes, target word split (~2,400 total), state shift, `xưng hô` pairs, and the exact chapter ending form before writing prose.
3. **Draft Prose:** Follow the genre register, `xưng hô` hierarchy, and anti-convert rules in [references/prose-and-anti-patterns.md](references/prose-and-anti-patterns.md). If the user supplies a writing sample, match its sentence rhythm and diction above all default style rules.
4. **Run Mechanical Check:** In Workspace Mode, run:
   ```bash
   python scripts/check_chapter.py chapters/chuong-NNN.md
   ```
   Fix every `FAIL` (and inspect `WARN` items). Never deliver a file that fails `check_chapter.py`.
5. **Mandatory Humanizer Pass:** **REQUIRED SUB-SKILL:** `humanizer`. Strip staged contrasts (*không phải X mà là Y*), one-line thematic closers, forced triads, mid-sentence em-dashes (`—`/`–`), convert-ese leftovers, exposition dumps, and stock physical clichés (*hít một hơi thật sâu*, *đồng tử co rút*, *khóe môi nhếch lên*). Re-run `python scripts/check_chapter.py` after final edits until `PASS`.
6. **Update Continuity & Pause:** Update `continuity.md` (time, location, injuries, inventory, character knowledge, `Bảng theo dõi phục bút`), then present the chapter and wait for user feedback before drafting the next chapter.

## Rationalization Table

| Excuse | Reality |
|---|---|
| "User asked for 'gọn lẹ / đừng dài dòng', so ~1,500 words is better." | "Gọn" means tight pacing without filler, not an under-developed 1,500-word sketch. Hit 2,000–3,000 words via rich conflict beats. |
| "Ending on a quiet cleanup or walk down the stairs feels natural." | Quiet fadeouts kill serial momentum. End on an irreversible action, reveal, causal incident, or pressured line. |
| "The draft feels long enough; I'll skip running `check_chapter.py`." | Eye estimates consistently undercount by 300–600 words and miss convert-ese. Always run the script in Workspace Mode. |
| "I'll ship fast now and fix continuity or length in the next chapter." | Unverified drafts leave broken injuries, forgotten foreshadowing, and pacing debt. Fix before delivery. |
| "Let me add two paragraphs of moonlight/scenery to reach 2,000 words." | Scenery padding is *thủy chữ*. Expand tactical friction, dialogue subtext, or sensory action instead. |

## Red Flags: STOP and Fix Before Delivering

- Chapter under 2,000 words (or script reports `FAIL` on length)
- Ending with the protagonist walking away peacefully, cleaning up, going to sleep, or thinking about "the road ahead"
- Long exposition paragraph explaining an artifact's lore right after it activates
- Any mid-sentence `—` / `–`, convert-ese (`bán thưởng`, `bất quá`, `cư nhiên`, `nhìn xem hắn`), or repeated physical clichés
- Forgotten injuries, broken `xưng hô` hierarchy, or unresolved arc foreshadowing
