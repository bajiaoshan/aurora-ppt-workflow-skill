"""Reusable OOXML, screenshot framing, device mockup masking, QR, and SVG rendering helpers."""

from __future__ import annotations

import io
import shutil
import subprocess
import tempfile
from collections import deque
from pathlib import Path
from typing import Optional

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from pptx.dml.color import RGBColor
from pptx.oxml.ns import qn
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Pt


def hex_to_rgb(hex_str: str) -> RGBColor:
    s = hex_str.lstrip("#")
    return RGBColor(int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16))


def set_no_shadow(shape) -> None:
    """Explicitly clear PowerPoint default theme shadow so flat hairlines and bars render crisp."""
    spPr = shape._element.spPr
    existing = spPr.find(qn("a:effectLst"))
    if existing is not None:
        spPr.remove(existing)
    spPr.append(OxmlElement("a:effectLst"))


def set_dual_font(
    run,
    size_pt: float,
    color_hex: str,
    *,
    latin: str = "Noto Sans",
    cjk: str = "Noto Sans SC",
    bold: bool = False,
) -> None:
    """Bind both Latin (<a:latin>) and East Asian (<a:ea>) typefaces cleanly in OOXML."""
    font = run.font
    font.name = latin
    font.size = Pt(size_pt)
    font.bold = bold
    font.color.rgb = hex_to_rgb(color_hex)

    rPr = run._r.get_or_add_rPr()
    for tag, typeface in (("a:latin", latin), ("a:ea", cjk), ("a:cs", latin)):
        el = rPr.find(qn(tag))
        if el is None:
            el = OxmlElement(tag)
            rPr.append(el)
        el.set("typeface", typeface)


def insert_picture_behind(slide, target_shape, image_path: Path, left: int, top: int, width: int, height: int, name: str = ""):
    """Insert a picture directly behind target_shape in spTree z-order."""
    pic = slide.shapes.add_picture(str(image_path), left, top, width, height)
    if name:
        pic.name = name
    spTree = slide.shapes._spTree
    spTree.remove(pic._element)
    idx = list(spTree).index(target_shape._element)
    spTree.insert(idx, pic._element)
    return pic


def remove_shape(slide, shape) -> None:
    slide.shapes._spTree.remove(shape._element)


def _rounded_mask(w: int, h: int, radius: int, scale: int = 4) -> Image.Image:
    m = Image.new("L", (w * scale, h * scale), 0)
    d = ImageDraw.Draw(m)
    d.rounded_rectangle([0, 0, w * scale - 1, h * scale - 1], radius=radius * scale, fill=255)
    return m.resize((w, h), Image.Resampling.LANCZOS)


def render_glow_framed_png(
    src_path: Path,
    out_path: Path,
    *,
    target_w_px: int = 1600,
    radius_px: int = 24,
    border_rgba: tuple[int, int, int, int] = (156, 120, 236, 255),
    border_px: int = 4,
    glow_rgba: tuple[int, int, int, int] = (124, 58, 237, 46),
    glow_blur: int = 26,
    glow_dy: int = 10,
) -> tuple[Path, int, int, int]:
    """Render a 2x-crisp rounded screenshot with soft outer glow on a transparent canvas.

    Returns (out_path, content_w_px, content_h_px, pad_px) so callers can align the
    visible screenshot border (excluding glow padding) to the slide grid.
    """
    src_img = Image.open(src_path).convert("RGBA")
    iw, ih = src_img.size
    cw = target_w_px
    ch = max(1, int(round(ih * (target_w_px / iw))))
    resized = src_img.resize((cw, ch), Image.Resampling.LANCZOS)

    pad = glow_blur * 2 + abs(glow_dy) + 8
    canvas_w = cw + 2 * pad
    canvas_h = ch + 2 * pad
    canvas = Image.new("RGBA", (canvas_w, canvas_h), (0, 0, 0, 0))

    # Soft outer glow
    glow_layer = Image.new("RGBA", (canvas_w, canvas_h), (0, 0, 0, 0))
    glow_mask = _rounded_mask(cw, ch, radius_px)
    glow_fill = Image.new("RGBA", (cw, ch), glow_rgba)
    glow_layer.paste(glow_fill, (pad, pad + glow_dy), glow_mask)
    glow_layer = glow_layer.filter(ImageFilter.GaussianBlur(glow_blur))
    canvas.alpha_composite(glow_layer)

    # Rounded clipped screenshot
    shot_layer = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    shot_layer.paste(resized, (0, 0), glow_mask)
    canvas.alpha_composite(shot_layer, (pad, pad))

    # Crisp vector-like rounded border (4x supersampled)
    if border_px > 0:
        ss = 4
        b_big = Image.new("RGBA", (cw * ss, ch * ss), (0, 0, 0, 0))
        bd = ImageDraw.Draw(b_big)
        bd.rounded_rectangle(
            [border_px * ss // 2, border_px * ss // 2, cw * ss - border_px * ss // 2 - 1, ch * ss - border_px * ss // 2 - 1],
            radius=radius_px * ss,
            outline=border_rgba,
            width=border_px * ss,
        )
        border_layer = b_big.resize((cw, ch), Image.Resampling.LANCZOS)
        canvas.alpha_composite(border_layer, (pad, pad))

    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_path, "PNG")
    return out_path, cw, ch, pad


def _flood_fill(mask: np.ndarray, seeds: list[tuple[int, int]]) -> np.ndarray:
    h, w = mask.shape
    visited = np.zeros((h, w), dtype=bool)
    q: deque[tuple[int, int]] = deque()
    for y, x in seeds:
        if 0 <= y < h and 0 <= x < w and mask[y, x] and not visited[y, x]:
            visited[y, x] = True
            q.append((y, x))
    while q:
        cy, cx = q.popleft()
        if cy > 0 and mask[cy - 1, cx] and not visited[cy - 1, cx]:
            visited[cy - 1, cx] = True
            q.append((cy - 1, cx))
        if cy + 1 < h and mask[cy + 1, cx] and not visited[cy + 1, cx]:
            visited[cy + 1, cx] = True
            q.append((cy + 1, cx))
        if cx > 0 and mask[cy, cx - 1] and not visited[cy, cx - 1]:
            visited[cy, cx - 1] = True
            q.append((cy, cx - 1))
        if cx + 1 < w and mask[cy, cx + 1] and not visited[cy, cx + 1]:
            visited[cy, cx + 1] = True
            q.append((cy, cx + 1))
    return visited


def _morph(mask: np.ndarray, radius_px: int, dilate: bool) -> np.ndarray:
    im = Image.fromarray((mask.astype(np.uint8) * 255), mode="L")
    k = radius_px * 2 + 1
    flt = ImageFilter.MaxFilter(k) if dilate else ImageFilter.MinFilter(k)
    return np.array(im.filter(flt)) > 127


def build_masked_screen_png(
    frame_blob: bytes,
    frame_left_emu: int,
    frame_top_emu: int,
    frame_w_emu: int,
    frame_h_emu: int,
    screenshot_path: Path,
    out_png: Path,
    *,
    vertical_anchor: str = "top",
    dpi: int = 360,
    bezel_bleed_px: int = 10,
    outer_guard_px: int = 4,
) -> tuple[int, int, int, int]:
    """Build a distortion-free, alpha-masked screen PNG aligned to a transparent device frame cutout.

    Returns (left_emu, top_emu, width_emu, height_emu) for placement behind the device frame.
    """
    frame_im = Image.open(io.BytesIO(frame_blob)).convert("RGBA")
    alpha = np.array(frame_im)[:, :, 3]
    fh, fw = alpha.shape

    inner_screen = _flood_fill(alpha < 200, [(fh // 2, fw // 2)])
    border_seeds = (
        [(0, x) for x in range(fw)]
        + [(fh - 1, x) for x in range(fw)]
        + [(y, 0) for y in range(fh)]
        + [(y, fw - 1) for y in range(fh)]
    )
    device_body = ~_flood_fill(alpha < 128, border_seeds)
    safe_mask = _morph(inner_screen, bezel_bleed_px, True) & _morph(device_body, outer_guard_px, False)

    sy, sx = np.where(safe_mask)
    bx0, bx1 = int(sx.min()), int(sx.max()) + 1
    by0, by1 = int(sy.min()), int(sy.max()) + 1

    iy, ix = np.where(inner_screen)
    ix0, ix1 = int(ix.min()), int(ix.max()) + 1
    iy0, iy1 = int(iy.min()), int(iy.max()) + 1

    left_emu = int(round(frame_left_emu + frame_w_emu * (bx0 / fw)))
    top_emu = int(round(frame_top_emu + frame_h_emu * (by0 / fh)))
    width_emu = int(round(frame_w_emu * ((bx1 - bx0) / fw)))
    height_emu = int(round(frame_h_emu * ((by1 - by0) / fh)))

    cw = max(1, int(round((width_emu / 914400.0) * dpi)))
    ch = max(1, int(round((height_emu / 914400.0) * dpi)))

    vx0 = int(round((ix0 - bx0) / (bx1 - bx0) * cw))
    vx1 = int(round((ix1 - bx0) / (bx1 - bx0) * cw))
    vy0 = int(round((iy0 - by0) / (by1 - by0) * ch))
    vy1 = int(round((iy1 - by0) / (by1 - by0) * ch))
    vw, vh = max(1, vx1 - vx0), max(1, vy1 - vy0)

    src = Image.open(screenshot_path).convert("RGB")
    sw, sh = src.size
    scale = max(vw / sw, vh / sh)
    rw, rh = max(vw, int(round(sw * scale))), max(vh, int(round(sh * scale)))
    resized = src.resize((rw, rh), Image.Resampling.LANCZOS)

    crop_x = (rw - vw) // 2
    crop_y = 0 if vertical_anchor == "top" else (rh - vh if vertical_anchor == "bottom" else (rh - vh) // 2)
    fitted_arr = np.array(resized.crop((crop_x, crop_y, crop_x + vw, crop_y + vh)))

    canvas_arr = np.zeros((ch, cw, 3), dtype=np.uint8)
    canvas_arr[vy0:vy1, vx0:vx1] = fitted_arr
    if vy0 > 0:
        canvas_arr[:vy0, vx0:vx1] = fitted_arr[0:1, :]
    if vy1 < ch:
        canvas_arr[vy1:, vx0:vx1] = fitted_arr[-1:, :]
    if vx0 > 0:
        canvas_arr[:, :vx0] = canvas_arr[:, vx0 : vx0 + 1]
    if vx1 < cw:
        canvas_arr[:, vx1:] = canvas_arr[:, vx1 - 1 : vx1]

    mask_crop = Image.fromarray((safe_mask[by0:by1, bx0:bx1].astype(np.uint8) * 255), mode="L")
    rgba = Image.fromarray(canvas_arr, mode="RGB").convert("RGBA")
    rgba.putalpha(mask_crop.resize((cw, ch), Image.Resampling.BILINEAR))

    out_png.parent.mkdir(parents=True, exist_ok=True)
    rgba.save(out_png, "PNG")
    return left_emu, top_emu, width_emu, height_emu


def prepare_qr_png(
    src_path: Path,
    out_path: Path,
    *,
    canvas_px: int = 800,
    pad_px: int = 24,
    radius_px: int = 44,
) -> Path:
    """Wrap a QR image in a crisp white quiet-zone rounded card for dark closing slides."""
    src = Image.open(src_path).convert("RGBA")
    inner_px = canvas_px - 2 * pad_px
    qr_resized = src.resize((inner_px, inner_px), Image.Resampling.LANCZOS)

    card = Image.new("RGBA", (canvas_px, canvas_px), (255, 255, 255, 255))
    card.alpha_composite(qr_resized, (pad_px, pad_px))
    card.putalpha(_rounded_mask(canvas_px, canvas_px, radius_px))

    out_path.parent.mkdir(parents=True, exist_ok=True)
    card.save(out_path, "PNG")
    return out_path


def find_chrome_executable() -> Optional[str]:
    for cand in (
        shutil.which("chrome"),
        shutil.which("google-chrome"),
        shutil.which("chromium"),
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    ):
        if cand and Path(cand).exists():
            return str(cand)
    return None


def render_svg_to_transparent_png(
    svg_inner: str,
    w_px: int,
    h_px: int,
    out_png: Path,
    *,
    scale: float = 2.0,
    chrome_exe: Optional[str] = None,
) -> Path:
    """Render an SVG fragment via headless Chrome using lossless black/white difference matting."""
    chrome = chrome_exe or find_chrome_executable()
    if not chrome:
        raise FileNotFoundError("Chrome/Chromium executable not found. Pass chrome_exe explicitly.")

    out_png.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="svg_matte_") as tmp:
        tmp_dir = Path(tmp)
        renders: dict[str, np.ndarray] = {}
        for bg_name, bg_hex in (("black", "#000000"), ("white", "#FFFFFF")):
            html_p = tmp_dir / f"{bg_name}.html"
            png_p = tmp_dir / f"{bg_name}.png"
            html = (
                f'<!doctype html><html><head><meta charset="utf-8">'
                f'<style>html,body{{margin:0;padding:0;width:{w_px}px;height:{h_px}px;overflow:hidden;background:{bg_hex};}}</style>'
                f'</head><body><svg width="{w_px}" height="{h_px}" viewBox="0 0 {w_px} {h_px}" '
                f'xmlns="http://www.w3.org/2000/svg">{svg_inner}</svg></body></html>'
            )
            html_p.write_text(html, encoding="utf-8")
            subprocess.run(
                [
                    chrome,
                    "--headless=new",
                    "--disable-gpu",
                    "--hide-scrollbars",
                    f"--window-size={w_px},{h_px}",
                    f"--force-device-scale-factor={scale}",
                    f"--screenshot={png_p}",
                    html_p.as_uri(),
                ],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            renders[bg_name] = np.array(Image.open(png_p).convert("RGB"), dtype=np.float32) / 255.0

        b_arr, w_arr = renders["black"], renders["white"]
        alpha = np.clip(1.0 - np.mean(w_arr - b_arr, axis=2), 0.0, 1.0)
        rgb = np.zeros_like(b_arr)
        nz = alpha > 1e-4
        rgb[nz] = np.clip(b_arr[nz] / alpha[nz, None], 0.0, 1.0)

        rgba = np.zeros((b_arr.shape[0], b_arr.shape[1], 4), dtype=np.uint8)
        rgba[:, :, :3] = np.round(rgb * 255.0).astype(np.uint8)
        rgba[:, :, 3] = np.round(alpha * 255.0).astype(np.uint8)
        Image.fromarray(rgba, mode="RGBA").save(out_png, "PNG")
    return out_png
