# Frameless Editorial Design System (Aurora Style)

## 1. Canvas & Grid

| Token | Value | Notes |
| --- | --- | --- |
| Slide size | `13.333 × 7.500 in` | Standard 16:9 widescreen (`1920 × 1080` at 144 DPI) |
| Left / right margin (`MX`) | `0.56 in` | Content width `CW = 12.213 in` |
| Header zone | `y = 0.34 – 1.37 in` | Identical across every content slide |
| Primary content zone | `y = 1.52 – 7.05 in` | Frameless columns, visuals, or 2×2 small-multiples |
| Column gutter | `0.24 – 0.44 in` | Separated by `1 pt` vertical hairlines, never heavy boxes |

## 2. Unified Content Slide Header

Every content slide shares the exact same header geometry so switching slides produces zero visual jitter:

| Element | Geometry (`in`) | Style |
| --- | --- | --- |
| Left accent pill | `x=0.56, y=0.43, w=0.068, h=0.47` | Rounded rectangle (`radius=0.45`), `#6D28D9`, no line, no shadow |
| Main headline | `x=0.75, y=0.34, w=12.023, h=0.58` | `Bahnschrift` + `Noto Sans SC`, `32 pt`, Bold, `#1E1B4B` |
| English subtitle | `x=0.75, y=0.96, w=12.023, h=0.32` | `Noto Sans`, `11.4 pt`, Regular, `#6D28D9` |
| Full divider line | `x=0.56, y=1.37, w=12.213, h=1 pt` | `#D6CBF0`, flat rectangle, no shadow |
| Left accent underline | `x=0.56, y=1.362, w=1.32, h=2.2 pt` | `#6D28D9`, flat rectangle, no shadow |

## 3. Color Tokens

### Light Content Slides
- Background base: soft lavender gradient `#F5F2FA` -> `#ECE4F8` / `#F6E7F8`
- Headline indigo: `#1E1B4B`
- Primary accent / English annotations: `#6D28D9`
- Vivid KPI / chart highlight: `#5B21F6`
- Section dot / sub-heading: `#3B1982`
- Body slate: `#334155` / `#524D64`
- Subtle divider hairline: `#D6CBF0` / `#CFC6DF`
- Soft tag pill background / text: `#E9E0FE` / `#5B21B6`

### Dark Cover & Closing Slides
- Background: deep aurora gradient (`#220038` -> `#4B2BE0` -> `#7138D8` -> `#E548DF`)
- Primary text: `#FFFFFF`
- Secondary / English subtitle & metadata: `#E6DCF5` / `#E4D8FF` (preserve high contrast; never apply dark `#6D28D9` on dark backgrounds)

## 4. Bilingual Typography Matrix

Always set both `<a:latin>` and `<a:ea>` in OOXML so mixed Chinese/English lines render cleanly across PowerPoint, WPS Office, and LibreOffice.

| Role | Latin Font | CJK Font | Size (`pt`) | Color (Light Slide) |
| --- | --- | --- | --- | --- |
| Cover title | `Bahnschrift` | `Noto Sans SC` | `23 – 46` | `#FFFFFF` (on dark) |
| Slide headline | `Bahnschrift` | `Noto Sans SC` | `32` Bold | `#1E1B4B` |
| English subtitle | `Noto Sans` | `Noto Sans SC` | `11.4` Regular | `#6D28D9` |
| TOC & section English annotations | `Noto Sans` | `Noto Sans SC` | `9.6 – 10.5` | `#6D28D9` |
| Column / step title | `Bahnschrift` | `Noto Sans SC` | `14 – 18` Bold | `#1E1B4B` / `#0A0A0D` |
| Body copy | `Noto Sans` | `Noto Sans SC` | `10.5 – 11.5` | `#334155` / `#524D64` |
| Tabular chart figures (optional) | `Ubuntu Mono` | `Noto Sans SC` | `10.8` | `#5B21F6` / `#524D64` |

Rule of thumb: avoid `Ubuntu Mono` / monospace in headings, subtitles, TOC notes, or prose. Reserve monospace strictly for vertically aligned chart numbers if needed.

## 5. Frameless Editorial Patterns

- **3-Column Problem / Solution**: Large muted step numerals (`01`, `02`, `03`), thin vertical divider hairlines (`1 pt`), short left accent bars (`0.04 in` wide), and a bold takeaway line at the bottom.
- **2×2 Benchmark Small-Multiples**: One centered vertical hairline + one horizontal hairline dividing 4 clean horizontal bar charts. Highlight the proposed system in `#5B21F6` and baselines in neutral grey.
- **Centered UI + 6 Margin Callouts**: Place a glow-framed UI screenshot in the center (`x = 3.1 – 10.2 in`), place `01–03` on the left and `04–06` on the right, and connect them with a single transparent SVG overlay rendered via headless Chrome difference matting.
- **Multi-Device Showcase**: Pair a full laptop mockup and a mobile mockup on the left two-thirds, separated by a vertical hairline from a crisp 3-metric KPI column on the right third.
