# `python-pptx` & OOXML Practical Pitfalls

Battle-tested engineering notes collected across 22 iterative deck builds.

## 1. Clearing PowerPoint's Default Theme Shadow

Shapes created via `slide.shapes.add_shape(...)` inherit the presentation theme's default `effectRef`, which renders a muddy drop shadow on thin `1 pt` divider hairlines and flat progress bars in PowerPoint and LibreOffice.

Fix: explicitly replace `<a:effectLst>` on `spPr` with an empty `<a:effectLst/>` element:

```python
from pptx.oxml.ns import qn
from pptx.oxml.xmlchemy import OxmlElement

def set_no_shadow(shape) -> None:
    spPr = shape._element.spPr
    existing = spPr.find(qn("a:effectLst"))
    if existing is not None:
        spPr.remove(existing)
    spPr.append(OxmlElement("a:effectLst"))
```

## 2. Bilingual Latin + East Asian Font Binding

Setting only `run.font.name = "Noto Sans"` writes `<a:latin typeface="Noto Sans"/>` but leaves `<a:ea>` unset, causing PowerPoint and WPS to fall back to Songti/SimSun for Chinese glyphs.

Fix: write both `<a:latin>` and `<a:ea>` (and `<a:cs>`) on `run._r.get_or_add_rPr()` via `set_dual_font()` in `scripts/ppt_helpers.py`.

## 3. Exact Z-Order Insertion Behind Device Mockups

`slide.shapes.add_picture(...)` always appends the new picture at the **top** of `spTree`, which covers the transparent device frame bezel and phone Dynamic Island.

Fix: remove the new picture element from the end of `spTree` and insert it at the exact index of the target device frame element:

```python
spTree = slide.shapes._spTree
pic = slide.shapes.add_picture(str(screen_png), left, top, width, height)
spTree.remove(pic._element)
frame_idx = list(spTree).index(device_frame._element)
spTree.insert(frame_idx, pic._element)
```

## 4. Non-Uniformly Scaled Mockup Frame PNGs

A laptop mockup PNG (e.g., `2200 × 1360`, ratio `1.618`) is often placed on a slide at slightly different dimensions (e.g., `7.60 × 4.42 in`, ratio `1.720`). If you composite a screenshot in frame-PNG pixel space, PowerPoint stretches the screenshot by `+6.3%` horizontally.

Fix: convert the screen bounding box to **slide inches** first, allocate the screenshot canvas at `int(w_in * dpi) × int(h_in * dpi)` (true physical slide aspect ratio), cover-fit the UI screenshot onto that canvas, and warp only the binary alpha mask to match. Result: `0.00%` screenshot distortion and sub-pixel bezel alignment.

## 5. Substring-Match Deletion Collisions

When removing placeholder shapes by searching text (e.g., `"学习端 Web"`), a legend or footer textbox on the same slide may also contain that substring and get silently deleted while the actual placeholder remains.

Fix: filter by BOTH `sh.shape_type == 1` (AutoShape) and an unambiguous unique token (e.g., `"real-learning-chat"`), and always assert post-edit shape presence + inspect rendered PNGs.

## 6. Headless LibreOffice Conversion on Windows

Running `soffice.exe --headless --convert-to pdf` directly from PowerShell can exit immediately or silently fail if another LibreOffice instance holds the default user profile lock.

Fix:
1. Pass a dedicated temporary profile: `-env:UserInstallation=file:///.../lo_profile`
2. Wait synchronously for process completion (`subprocess.run` or PowerShell `Start-Process -Wait -PassThru`).
3. Render the resulting PDF to crisp PNGs via `pymupdf` (`page.get_pixmap(dpi=150)`).

## 7. Lossless Transparent SVG Overlays via Headless Chrome

PowerPoint's native curved connectors are difficult to route cleanly around dense UI screenshots. Authoring an SVG overlay and screenshotting it in headless Chrome gives exact cubic Beziers, arrowheads, and dashed focus boxes, but standard Chrome screenshots output opaque RGB.

Fix: render the exact same SVG twice — once on `#000000` (`C_black`) and once on `#FFFFFF` (`C_white`) — then recover lossless anti-aliased RGBA via difference matting:

```python
alpha = np.clip(1.0 - np.mean(C_white - C_black, axis=2), 0.0, 1.0)
rgb = np.where(alpha[..., None] > 1e-4, np.clip(C_black / np.maximum(alpha[..., None], 1e-4), 0.0, 1.0), 0.0)
```
