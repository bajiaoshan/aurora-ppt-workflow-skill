# Visual QA & Minimalism Audit Checklist

Run this audit on every presentation before final delivery.

## 1. Typography & Color Consistency

- [ ] Every content slide subtitle sits at the exact same `(x, y)` with unified font (`Noto Sans`), size (`11.4 pt`), and color (`#6D28D9`).
- [ ] Cover and closing slides use the same `Noto Sans` font family for English text while preserving high-contrast light colors (`#E6DCF5` / `#E4D8FF`) on dark backgrounds.
- [ ] TOC title (`TABLE OF CONTENTS`) and all chapter English annotations match the unified font and `#6D28D9` color.
- [ ] No unintended monospace fonts (`Ubuntu Mono`, `Consolas`, `Courier New`) leak into prose, subtitles, domain labels, or TOC items.
- [ ] All single-line English sub-labels stay on one line without orphan word wraps.

## 2. Clutter & Redundancy Purge (简约清晰)

Scan every slide and delete micro-text that adds visual noise without new information:

| Clutter Pattern | Example | Action |
| --- | --- | --- |
| Floating header corner badge | `100 题端到端 + 545 页离线`, `左上角 = 最优效率区` | Delete; widen main title box to full `12.02 in` |
| Panel top-right grey micro-hint | `近 7 天实时`, `探活 · 试跑 · 启停`, `WW12 + XOR14 · n=26` | Delete; the panel title and screenshot speak for themselves |
| Redundant text beside tag pills | `Native / DSH / Pi` right next to `核心中枢 · Agent Core` | Delete the grey suffix; keep the clean pill only |
| Stale cross-page references | `实证第 8 页`, `衔接第 14 页` | Delete (along with decorative dash shapes); page numbers break whenever slides are reordered |
| Dense bottom footnotes | Small `8.8 pt` grey disclaimers at `y > 7.0 in` | Delete from slide; move to speaker notes if needed |
| Redundant bottom summary recaps | Long text repeating the 6 callouts already shown above | Delete |
| Breadcrumb tags on single slides | `● 05 Section Name \| domain.com` in top-right | Delete so all slide headers remain uniform |

After deleting bottom elements, check adjacent vertical hairlines and shorten them so they terminate cleanly at the bottom of the remaining text.

## 3. Structural Sync & Table of Contents

- [ ] Check for open editor lock files (`~$*.pptx`) and confirm the latest user-saved `.pptx` timestamp before patching.
- [ ] Verify every slide title reflects the final terminology (e.g., consistent product naming across all slides).
- [ ] Rebuild Slide 02 TOC directly from the actual slide order in the deck so every content slide maps cleanly to a TOC section in ascending order with zero dead references.
- [ ] Verify zero unreplaced placeholder texts (`替换截图：...`, `screenshots/*.png`) remain on delivered slides.

## 4. Device Mockups, Screenshots & QR Codes

- [ ] Every embedded UI screenshot has `0%` aspect distortion (fitted to true slide-inch dimensions, not stretched PNG dimensions).
- [ ] Device screen edges tuck behind the opaque bezel with zero white hairline seams and zero rectangular corners poking outside rounded device shells.
- [ ] Device frames (bezels, laptop base, phone Dynamic Island, side buttons) stay strictly above screen screenshots in `spTree` z-order.
- [ ] Phone Dynamic Island does not collide with status-bar clock, signal indicators, or app header.
- [ ] Closing slide QR code has a clean white quiet zone, smooth rounded corners, and passes an actual phone camera scan test.

## 5. Mandatory Post-Edit Assertions

Add programmatic checks at the end of every patch script so silent bugs cannot slip through:

```python
# 1. Confirm expected slide count
assert len(prs.slides) == EXPECTED_SLIDES

# 2. Confirm placeholders were removed
for slide in prs.slides:
    for sh in slide.shapes:
        if sh.has_text_frame:
            assert "替换截图" not in sh.text_frame.text
            assert "qr-code.png" not in sh.text_frame.text

# 3. Confirm critical non-placeholder text was NOT accidentally deleted
#    (guards against broad substring-match collisions!)
assert any("expected legend text" in sh.text_frame.text for sh in target_slide.shapes if sh.has_text_frame)
```

Then render all slides with `scripts/render_qa.py` and visually inspect the contact sheets plus full-resolution renders of every modified slide.
