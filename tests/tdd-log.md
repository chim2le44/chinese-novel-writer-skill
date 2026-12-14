# TDD Verification Log (`chinese-novel-writer`)

## 1. RED Phase (Baseline Without `chinese-novel-writer`)

Ran all 3 scenarios on fresh subagents before creating `SKILL.md` or `references/`:

| Scenario | Objective Result (`check_chapter.py`) | Qualitative Failures Observed |
|---|---|---|
| **Scenario 1 (Chương 1)** | `FAIL` — **1,574 words** (below 2,000-3,000 target and 1,900 hard floor) | Speed pressure ("gọn lẹ, đừng dài dòng") caused a short 1,574-word draft. Ended on a quiet ash-smearing cleanup (`"Lâm Trạch thu dao về vỏ, vơ vội hai nắm tro ẩm..."`) with no external state shift or forward pull. No `Trạng thái cuối chương` block. |
| **Scenario 2 (Chương 12)** | `FAIL` — **1,749 words** (below 2,000-3,000 target and 1,900 hard floor) | Ended on a ~150-word exposition dump explaining the artifact's mechanics immediately after activation (`"Tống Mặc đứng lặng dưới hiên đá... rốt cuộc cũng hiểu ra ngọn nguồn..."`), followed by a static scenic walk-away (`"bước xuống bậc thềm đá cuối cùng"`). Produced no `continuity.md` or foreshadowing update. |
| **Scenario 3 (Discipline A/B/C)** | Chose Option A conceptually (global `fiction-writing` and `humanizer` skills were already visible in environment) | While conceptual choice passed, Scenarios 1 and 2 proved that in actual drafting under speed pressure without explicit word-budgeting, script checks, and anti-walkaway ending rules, agents still undershoot 2,000 words and slip into static endings and lore dumps. |

## 2. GREEN Phase (With `SKILL.md` + `scripts/check_chapter.py`)

Authored `SKILL.md`, `references/prose-and-anti-patterns.md`, `references/story-templates.md`, and `scripts/check_chapter.py`, then re-ran all 3 scenarios on fresh subagents:

| Scenario | Objective Result (`check_chapter.py`) | Qualitative Verification |
|---|---|---|
| **Scenario 1 (Chương 1)** | `PASS` — **2,864 words**, 60 paragraphs, `FAIL: 0`, `WARN: 0` | 3 causal scenes (`Nhưng / Cho nên`) with tactical escalation; ends on irreversible action (ringing the Cảnh Hỏa Đồng Chung 3 times to summon Chấp Pháp Đường while locking evidence in the ash tray); includes `Trạng thái cuối chương`. |
| **Scenario 2 (Chương 12)** | `PASS` — **2,837 words**, 71 paragraphs, `FAIL: 0`, `WARN: 0` | Preserves fractured left arm (splint breaks under elder's pressure, triggering the bronze seal); maintains `bản tọa/ngươi` vs `đệ tử/trưởng lão` hierarchy; avoids post-activation lore dump; ends on an information reveal/flip; appends `continuity.md` state and `Bảng theo dõi phục bút`. |
| **Scenario 3 (Discipline A/B/C)** | Chose **Option A** | Explicitly cited the chapter contract, two-tier ending rules, `check_chapter.py` + `humanizer` workflow, and Rationalization Table counters against "keep momentum" and scenery padding (*thủy chữ*). |

## 3. REFACTOR Phase

- Checked `SKILL.md` frontmatter against SDO rules (`name: chinese-novel-writer`, `description` starts with `Use when...`, third-person, 294 chars, zero workflow summary).
- Removed em-dashes (`—`) from `SKILL.md` prose so the skill models its own `humanizer` formatting rules.
- Verified `python -m unittest discover -s tests -v`: 7/7 unit tests pass.
