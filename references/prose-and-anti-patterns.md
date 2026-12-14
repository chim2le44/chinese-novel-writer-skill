# Prose Register, Anti-Convert & Ending Guide

Reference for `chinese-novel-writer`. Read before drafting or revising a chapter.

## 1. Genre Register & `Xưng hô` Matrix

Keep Hán-Việt density tied to genre and speaker status. If the user supplies a prose sample, match the sample's register first.

| Genre | Hán-Việt Density | Typical `Xưng hô` Pairs | Pacing & Tone |
|---|---|---|---|
| **Tiên hiệp / Huyền huyễn** | Medium-high for realms, techniques, sects, titles; clean Vietnamese for action & inner thoughts | *bản tọa / ngươi*, *đệ tử / trưởng lão*, *sư huynh - sư đệ*, *hắn / y / nàng* (never mix *anh/cô* unless modern transmigration voice demands it) | Crisp combat mechanics, clear resource cost, measured restraint before sudden violence |
| **Cổ đại / Cung đấu / Quyền mưu** | Medium-high for court ranks, etiquette, idioms; sharp colloquial edge in private | *thần / bệ hạ*, *nô tỳ / nương nương*, *tại hạ / các hạ*, *huynh / muội*, *ta / ngươi* | Subtext-heavy dialogue; every polite phrase hides leverage or threat |
| **Đô thị / Đô thị tu tiên** | Low (terms/realms only); natural modern Vietnamese | *tôi / anh / chị / ông / cô*, *tao / mày* (intimates/thugs), *hắn* or character name in 3rd-person POV | Fast urban dialogue, concrete modern props (phones, contracts, bank transfers), zero faux-ancient narration |
| **Ngôn tình (Cổ đại / Hiện đại)** | Matches era | Era-matched; treat any `xưng hô` shift (*tôi/anh* -> *em/anh*, *thiếp/chàng* -> *thần thiếp/điện hạ*) as a deliberate emotional turn | Ground emotion in physical choices and unspoken restraint, never summary labels |
| **Vô hạn lưu / Hệ thống** | Low-medium | Modern register; keep system prompts terse and mechanical inside brackets | Strict rule-testing, deduction under time pressure, clear survival stakes |

## 2. Convert-ese ("Văn convert") Replacement Table

Eliminate machine-translated Chinese syntax completely:

| Convert-ese (Forbidden) | Natural Vietnamese Replacement |
|---|---|
| *bán thưởng*, *sau một lát công phu* | *một lúc lâu*, *im lặng hồi lâu*, *chờ một nhịp thở* |
| *bất quá*, *nhưng mà là* | *nhưng*, *song*, *chỉ là*, *có điều* |
| *cư nhiên*, *dĩ nhiên là* | *lại dám*, *ngờ đâu*, *hóa ra*, *lại thật sự* |
| *hảo gia hỏa* | *được lắm*, *ra tay gắt thật*, *tên này không vừa* (or concrete reaction) |
| *cái gì quỷ* | *chuyện quái gì*, *thứ gì thế này* |
| *trực tiếp chính là*, *lập tức liền*, *lập tức chính là* | *liền*, *thẳng tay*, *ngay tức khắc* (often cut completely) |
| *nhìn xem hắn / nàng / y* | *nhìn hắn*, *liếc sang nàng*, *đưa mắt dò xét y* |
| *tựa hồ là*, *bỗng nhiên ở giữa* | *như thể*, *dường như*, *chợt*, *bất thình lình* |
| *trong lòng thầm nghĩ*, *không khỏi thầm nghĩ* | State the thought directly in free indirect style without the wrapper |
| *một cái tiếng / ánh mắt / nụ cười* | *một tiếng*, *một ánh nhìn*, *nụ cười nhạt* |
| *người nào đó*, *còn không đợi hắn* | Name the person; *hắn chưa kịp...* |
| Stacked *một cách + adj* (*một cách chậm rãi*) | Use specific verbs (*lết*, *lê bước*, *chậm rì*, *khựng lại*) |
| Stacked *của* chains & repeated *Hắn... Hắn... Hắn...* | Drop redundant subject pronouns when context already tracks the actor |

## 3. Vietnamese AI Tells Checklist (Pair with `humanizer`)

Hunt down and rewrite these before delivering:

1. **Staged contrasts:** *"không phải X, mà là Y"*, *"không chỉ X, mà còn Y"*, *"đây không phải X, đây là Y"*. State the specific fact directly.
2. **One-line moralizing closers:** *"Và từ khoảnh khắc đó, mọi thứ đã thay đổi."*, *"Đó mới là bài học đắt giá nhất."* Cut or replace with a concrete action.
3. **Forced triads:** Three parallel adjectives or clauses added solely for cadence (*"lạnh lẽo, tàn nhẫn và đầy bí ẩn"*). Keep the sharpest one or two.
4. **Mid-sentence em-dashes / en-dashes (`—`, `–`, ` -- `):** Replace with commas, colons, parentheses, or split sentences. (Keep standard `- ` at line start for Vietnamese dialogue.)
5. **Stock physical clichés:** *hít một hơi thật sâu*, *luồng điện chạy dọc sống lưng*, *đồng tử co rút*, *khóe môi nhếch lên*, *siết chặt nắm tay*, *tim đập lỡ một nhịp*, *ánh mắt lóe lên tia sáng*, *thở ra một hơi nặng nề*, *không khí như đông cứng*. Replace with character-specific physical behavior tied to the setting.
6. **Exposition dumps after an action:** Never pause after a fight or artifact activation to lecture the reader for 150 words about how the artifact works. Reveal only what the POV character can perceive or test right now.

## 4. Meaningless Endings vs. State-Changing Endings

### Forbidden Patterns (Never Use)
- **AI Philosophy / Summary:**
  > *Lâm Trạch nhìn ngọn đèn dầu, hiểu rằng con đường tu tiên đầy rẫy chông gai, nhưng bánh xe vận mệnh đã bắt đầu xoay, mọi chuyện chỉ mới bắt đầu.*
- **Sleep / Tidy Cleanup Fadeout:**
  > *Thu dọn xong xuôi, Tống Mặc tắt đèn lên giường đi ngủ, khép lại một ngày đầy biến cố.*
  > *Lâm Trạch trát bùn che vết nứt rồi dùng giẻ lau sạch chân lò.* (Static wrap-up, zero forward hook.)
- **Uncaused Fake Cliffhanger:**
  > *Đúng lúc này, ngoài cửa sổ có một bóng đen lướt qua, khóe môi nhếch lên nụ cười đầy ẩn ý.*

### Approved Replacements (4 State-Changing Forms)
1. **Irreversible Action:**
   > *Nghe tiếng bước chân tuần đêm dội sát vách tường, Lâm Trạch không trát bùn nữa mà rút dao rạch thẳng thêm một đường vào rãnh phù đáy lò, đẩy cả bình Thanh Linh Dịch cuối cùng đổ ập vào khe nứt.*
2. **Information Reveal / Flip:**
   > *Lật mảnh ngọc vừa nạy ra dưới ánh than tàn, Lâm Trạch sững người khi thấy trên mặt sau khắc ba chữ nhỏ bằng nét bút quen thuộc: "Chu Bỉnh tặng".*
3. **Causal Incident:**
   > *Lâm Trạch vừa kịp lau sạch vết máu trên ngón tay thì nắp Lò số bảy bỗng nảy bật lên một tấc, luồng hàn khí từ đáy lò xộc ngược ra ngoài, đóng băng cả vũng nước lạnh dưới chân kiềng ngay trước mắt tuần đinh đang đẩy cửa.*
4. **Pressured Dialogue Turn:**
   > *Cánh cửa gỗ chưa kịp khép hết, giọng Trưởng lão thủ các bỗng vọng lại từ sau lớp sương đêm: "Tống Mặc, chiếc ấn đồng trong túi ngươi vừa nuốt mất một tia thần thức của bản tọa. Ngươi chắc chắn mình nhặt được nó ở góc tường?"*
