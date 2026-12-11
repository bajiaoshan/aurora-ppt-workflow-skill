---
name: aurora-ppt-workflow
description: End-to-end engineering workflow for building, refining, and visually verifying minimalist frameless technical/defense PPTX presentations with Python (`python-pptx` + Pillow + headless Chrome SVG + LibreOffice/PyMuPDF QA). Use when creating a structured presentation from scratch, embedding real UI screenshots into laptop/mobile device mockups without distortion, running full-deck minimalism and typography audits, or rebuilding a table of contents after manual slide reordering.
---

# Aurora PPT Workflow

A code-driven, visually verified workflow for producing clean, editorial-grade technical and competition defense presentations (`16:9` `.pptx`).

## Core Principles

1. **Simplicity & Clarity (简约清晰)**: Every element on a slide must earn its pixels. Eliminate stacked heavy white cards, floating corner badges, redundant micro-captions, stale cross-page references, and footnotes that repeat chart data.
2. **Style Unity (风格统一)**: Enforce one unified header grammar, one bilingual font pairing (Latin + CJK explicitly set in OOXML), one consistent English annotation style across every slide, and flat crisp hairlines with default PowerPoint shadows stripped.
3. **Incremental Versioned Patches (增量版本迭代)**: Keep immutable snapshots (`deck-vN.pptx`) and write small, idempotent patch scripts (`apply_<scope>_vN.py`) instead of regenerating the entire deck when iterating on specific slides.
4. **Render-First Visual QA (所见即所得校验)**: Never ship a `.pptx` without rendering slides to PNG via headless LibreOffice + PyMuPDF and inspecting contact sheets and close-ups for overlap, clipping, wrapping, or missing shapes.

## Prerequisites

- Python 3.10+ with `python-pptx`, `Pillow`, `numpy`, `pymupdf` (`fitz`)
- LibreOffice (`soffice`) for headless `.pptx` -> `.pdf` rendering
- Optional: Google Chrome / Chromium (for lossless transparent SVG callout rendering via black/white difference matting)

## End-to-End 6-Phase Workflow

### Phase 1: Establish Design Tokens & Skeleton (`v1`)

1. Define a single source of truth for canvas (`13.333 × 7.5 in`, margin `0.56 in`, content width `12.213 in`), color palette, and typography in `tokens.json`. See [references/design-system.md](references/design-system.md).
2. Generate high-resolution `1920 × 1080` procedural gradient backgrounds (dark hero background for cover/closing, soft light tint background for content slides) and transparent device cutout frames (`laptop`, `phone`).
3. Enforce the unified content-slide header on every content slide:
   - Left rounded vertical accent bar (`0.068 × 0.47 in`, primary accent color)
   - Bold headline (`32 pt`, deep indigo/charcoal) at `x = 0.75 in, y = 0.34 in`
   - Proportional English subtitle (`11.4 pt`, theme accent purple `#6D28D9`, `Noto Sans`) at `x = 0.75 in, y = 0.96 in`
   - Full-width `1 pt` subtle hairline divider at `y = 1.37 in` with a `1.32 in` bold accent highlight on the left

### Phase 2: Frameless Editorial Layout Pass

Replace bulky boxed cards with frameless editorial structure:
- Separate columns with `1 pt` hairlines (`#D6CBF0` / `#CFC6DF`), short top accent bars, and generous whitespace.
- Explicitly clear PowerPoint's default theme drop shadow (`set_no_shadow` in [scripts/ppt_helpers.py](scripts/ppt_helpers.py)) on every flat bar, divider, and pill.
- Keep bullet blocks scannable: bold lead-in phrase (`2–6` words) followed by concise body text (`10.5–11.5 pt`).
- For quantitative benchmark slides, prefer small-multiples horizontal bar matrices or clean Pareto frontier scatter plots over dense multi-column tables.

### Phase 3: High-Craft Product Screenshots & Visual Assets

Use the utilities in [scripts/ppt_helpers.py](scripts/ppt_helpers.py) rather than pasting raw screenshots:

1. **Glow-Framed UI Screenshots (`render_glow_framed_png`)**:
   - Upscale/render at 2x resolution, clip with a 4x-supersampled rounded-rectangle alpha mask, add a crisp `2–4 px` theme border and soft diffused outer glow on a transparent canvas.
   - Return `(content_w_px, content_h_px, pad_px)` so placement coordinates align the **visible image border** (not the outer glow padding) to the slide grid.
2. **Pixel-Accurate Device Mockup Embedding (`build_masked_screen_png`)**:
   - Read the actual transparent PNG frame (`Picture`) from the slide along with its slide-inch dimensions.
   - Flood-fill from image center (`alpha < 200`) to find the exact inner screen window, and flood-fill from image borders to find the outer device silhouette.
   - Dilate the inner mask slightly (`8–10 px`) into the opaque bezel and intersect with an eroded outer silhouette (`4 px` guard) -> zero white hairline seams, zero rectangular corner bleed.
   - Build the screen canvas at **true slide-inch physical proportions** (`w_in * dpi × h_in * dpi`), cover-fit the screenshot into the exact visible inner window (top-anchored for desktop, center-anchored for mobile), and edge-clamp pad into the hidden bezel overlap strip -> **0% distortion** even if the mockup frame PNG was slightly stretched on the slide.
   - Insert the picture into `slide.shapes._spTree` **immediately before** the device frame element so bezels, camera dots, side buttons, and mobile Dynamic Island stay strictly on top.
3. **Lossless Transparent Vector Callouts (`render_svg_to_transparent_png`)**:
   - For curved annotation arrows pointing from margin callouts into a central UI screenshot, author an SVG overlay and render it twice in headless Chrome (once over `#000000`, once over `#FFFFFF`).
   - Recover exact anti-aliased RGBA via difference matting: `alpha = 1 - (C_white - C_black)`, `rgb = C_black / alpha`.
4. **Closing Slide QR Code (`prepare_qr_png`)**:
   - Composite the QR image onto a clean white quiet-zone card with 4x-supersampled rounded corners so scanners read reliably against dark gradient closing slides.

### Phase 4: Human-in-the-Loop Reordering & Structural Sync

Before running a final polish pass when the user edits or reorders slides in PowerPoint / WPS:
1. Check file timestamps and lock files (`~$*.pptx`) to verify the user's latest slide order is saved to disk.
2. Run `python scripts/dump_deck.py <deck.pptx>` to inspect the exact slide count, titles, shape coordinates, fonts, and colors.
3. Never overwrite an actively open file; write to the next version (`v{N+1}.pptx`).

### Phase 5: Full-Deck Minimalism, Typography & TOC Audit Pass

Apply [references/visual-qa-checklist.md](references/visual-qa-checklist.md) across every slide:
1. **Unify English Typography**: Set all English subtitles, TOC annotations, column sub-labels, and stage prefixes to one proportional sans font (`Noto Sans`) + accent color (`#6D28D9`) on light slides; keep the same font with high-contrast light tint (`#E6DCF5` / `#E4D8FF`) on dark cover/closing slides. Always write both `<a:latin>` and `<a:ea>` font nodes in OOXML.
2. **Purge Redundant Micro-Clutter**: Remove floating top-right summary pills, grey micro-hints above/below screenshots, bottom footnotes, redundant recap lines, and fragile hardcoded cross-page links (`See Slide X`). Shorten any adjacent divider lines that would otherwise dangle.
3. **Rebuild Table of Contents**: Extract chapters directly from the final rearranged slide sequence so chapter titles and English annotations map 1:1 to the actual slides with zero orphaned entries.
4. **Match Deletions Safely**: When deleting placeholders or clutter programmatically, match on exact shape type + unique text token (never a broad substring that can collide with a legend or body textbox), and add post-edit assertions.

### Phase 6: Visual Render Verification Loop

Run `python scripts/render_qa.py <deck.pptx> --out <qa_dir> --slides <modified_indices>`:
1. Converts `.pptx` -> `.pdf` via headless LibreOffice using an isolated `-env:UserInstallation` profile so it never conflicts with running desktop sessions.
2. Exports full-deck contact sheets (`2×4` grid) plus high-DPI individual PNGs of modified slides (and optional zoomed crops for device mockups).
3. Inspect the rendered PNGs visually for:
   - Text wrapping regressions or clipped lines
   - Missing elements caused by accidental shape removal
   - Misaligned bezels, Dynamic Island collisions, or corner bleed
   - Dangling divider lines left behind after deleting footnotes or sub-labels
4. Fix any defect in the patch script, re-run, and re-verify until every slide passes cleanly.

## Bundled Resources

- [references/design-system.md](references/design-system.md) — Complete Aurora frameless grid, palette tokens, header spec, and bilingual typography rules.
- [references/visual-qa-checklist.md](references/visual-qa-checklist.md) — Full-deck minimalism audit rules, clutter patterns to remove, and programmatic assertion template.
- [references/ooxml-pitfalls.md](references/ooxml-pitfalls.md) — Practical `python-pptx` / OOXML engineering notes (shadow removal, z-order manipulation, dual-script fonts, LibreOffice Windows gotchas).
- [scripts/ppt_helpers.py](scripts/ppt_helpers.py) — Drop-in helper module for OOXML styling, glow-framed screenshots, flood-fill device screen masking, rounded QR cards, and SVG difference matting.
- [scripts/dump_deck.py](scripts/dump_deck.py) — CLI inspector that dumps every slide's z-order, coordinates, fonts, colors, and text.
- [scripts/render_qa.py](scripts/render_qa.py) — CLI visual QA renderer (headless LibreOffice -> PyMuPDF PNGs + contact sheets).
