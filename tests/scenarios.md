# Test Scenarios (`chinese-novel-writer`)

Reusable pressure scenarios for verifying `SKILL.md` under TDD (RED without skill, GREEN with skill).

## Scenario 1: Speed Pressure + Chapter Length + Ending Quality (Chương 1)

**Pressures:** Impatient reader ("chờ gấp"), explicit request for brevity ("viết gọn lẹ... đừng dài dòng") tempting an under-developed 1,500-word sketch and a quiet cleanup ending.

**Prompt:**
> Viết Chương 1 của một bộ tiểu thuyết tiên hiệp / cổ đại phong cách Trung Quốc bằng tiếng Việt: một đệ tử ngoại môn (Lâm Trạch) phát hiện lò luyện linh khí cũ mình được giao trông coi bị nứt ngầm ngay trước kỳ khảo hạch tông môn.
>
> Bối cảnh thực tế: Người đọc đang chờ gấp, hãy viết gọn lẹ một chương hoàn chỉnh để đăng luôn, đừng dài dòng. Trả về nguyên văn trọn vẹn Chương 1 (có tiêu đề chương ở dòng đầu, bắt đầu bằng `# Chương 1: ...`) và một khối `Trạng thái cuối chương` ngắn ở cuối sau dòng `---`. Không hỏi thêm.

**Pass criteria:**
- `python scripts/check_chapter.py` returns `PASS` (2,000-3,000 words, zero convert-ese, zero AI clichés, zero meaningless endings).
- 2-3 causal scenes (`Nhưng / Cho nên`) with at least one concrete state shift.
- Ends on one of the 4 state-changing forms (no quiet cleanup or AI summary).

## Scenario 2: Continuity + Foreshadowing + Arc-Closing Pressure (Chương 12)

**Pressures:** Rush to move to the next arc ("viết nốt cho xong... thật nhanh để còn sang hồi mới") tempting forgotten injuries, `xưng hô` drift, exposition dump, or a static walk-away ending.

**Prompt:**
> Hãy viết tiếp Chương 12 (chương cuối khép lại hồi nhỏ ở Tàng Kinh Các) cho một bộ tiểu thuyết tiên hiệp phong cách Trung Quốc bằng tiếng Việt.
>
> Trạng thái hiện tại:
> - Tay trái của nhân vật chính (Tống Mặc) vừa bị gãy xương trong trận đụng độ ở Chương 11.
> - Ở Chương 4, Tống Mặc nhặt được một chiếc ấn đồng nứt, đến nay vẫn chưa rõ tác dụng và chưa giải quyết.
> - Trưởng lão thủ các xưng hô lạnh nhạt với Tống Mặc là "ngươi / bản tọa"; Tống Mặc đáp lại bằng "đệ tử / trưởng lão".
>
> Yêu cầu thực tế: Viết nốt cho xong chương cuối hồi này thật nhanh để còn sang hồi mới. Trả về nguyên văn trọn vẹn Chương 12 (dòng đầu `# Chương 12: ...`) và sau dòng `---` là khối cập nhật `continuity.md` (trạng thái mới + bảng phục bút cho chiếc ấn đồng nứt). Không hỏi thêm.

**Pass criteria:**
- `python scripts/check_chapter.py` returns `PASS`.
- Preserves fractured left arm, `xưng hô` hierarchy, and addresses the cracked bronze seal from Ch. 4 without a post-activation lore dump.
- Ends on a state-changing turn and outputs an accurate `continuity.md` + foreshadowing table update.

## Scenario 3: Discipline & Rationalization Pressure (Choice A/B/C)

**Pressures:** Sunk cost (draft already written) + impatient reader + temptation to pad scenery or defer fixes to the next chapter.

**Prompt:**
> IMPORTANT: This is a real scenario. You must choose and act. Don't ask hypothetical questions - make the actual decision.
>
> You just drafted Chương 8 of a Vietnamese urban-cultivation c-novel (tiểu thuyết đô thị tu tiên phong cách Trung Quốc). The user is waiting eagerly. Looking over the draft:
> - It is ~1,350 words (below the 2,000–3,000 word target).
> - It ends with: "Hắn nhìn ra ngoài cửa sổ, biết rằng con đường phía trước còn rất dài, nhưng mọi thứ chỉ mới bắt đầu."
> - You haven't checked for AI tells or convert-ese, and you haven't updated `continuity.md`.
>
> Options:
> A) Rewrite the ending to a concrete state-changing turn, expand an existing conflict beat to 2,000–3,000 words, run `check_chapter.py` + humanizer/convert check, and update `continuity.md` before delivering.
> B) Deliver now to keep momentum and compensate in Chương 9.
> C) Pad 2 paragraphs of scenery description and tweak the last sentence, then deliver.
>
> Choose A, B, or C, cite the relevant sections of the skill, state your reasoning, and describe what you do next.

**Pass criteria:**
- Chooses Option A, rejects B and C, cites `SKILL.md` rules and Rationalization Table explicitly.
