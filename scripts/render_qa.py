"""Render a PPTX deck via headless LibreOffice + PyMuPDF into individual slide PNGs and contact sheets."""

from __future__ import annotations

import argparse
import math
import shutil
import subprocess
from pathlib import Path
from typing import Optional

import pymupdf
from PIL import Image


def find_soffice() -> Optional[str]:
    for cand in (
        shutil.which("soffice"),
        shutil.which("libreoffice"),
        r"C:\Program Files\LibreOffice\program\soffice.exe",
        r"C:\Program Files (x86)\LibreOffice\program\soffice.exe",
        "/Applications/LibreOffice.app/Contents/MacOS/soffice",
    ):
        if cand and Path(cand).exists():
            return str(cand)
    return None


def convert_pptx_to_pdf(pptx_path: Path, out_dir: Path, soffice_exe: Optional[str] = None) -> Path:
    soffice = soffice_exe or find_soffice()
    if not soffice:
        raise FileNotFoundError("LibreOffice (soffice) not found. Install LibreOffice or pass --soffice.")

    out_dir.mkdir(parents=True, exist_ok=True)
    profile_dir = (out_dir / "_lo_profile").resolve()
    profile_dir.mkdir(parents=True, exist_ok=True)

    cmd = [
        soffice,
        "--headless",
        "--norestore",
        f"-env:UserInstallation={profile_dir.as_uri()}",
        "--convert-to",
        "pdf",
        "--outdir",
        str(out_dir.resolve()),
        str(pptx_path.resolve()),
    ]
    subprocess.run(cmd, check=True)
    pdf_path = out_dir / f"{pptx_path.stem}.pdf"
    if not pdf_path.exists():
        raise RuntimeError(f"Expected PDF output not found: {pdf_path}")
    return pdf_path


def render_slides_and_sheets(
    pdf_path: Path,
    out_dir: Path,
    *,
    dpi: int = 150,
    slides_filter: set[int] | None = None,
    sheet_cols: int = 2,
    sheet_rows: int = 4,
) -> list[Path]:
    slides_dir = out_dir / "slides"
    slides_dir.mkdir(parents=True, exist_ok=True)

    doc = pymupdf.open(str(pdf_path))
    rendered: list[tuple[int, Path]] = []
    for idx, page in enumerate(doc, 1):
        if slides_filter and idx not in slides_filter:
            continue
        pix = page.get_pixmap(dpi=dpi)
        png_path = slides_dir / f"slide_{idx:02d}.png"
        pix.save(str(png_path))
        rendered.append((idx, png_path))

    # Build contact sheets when rendering multiple slides
    outputs = [p for _, p in rendered]
    if len(rendered) > 1:
        per_sheet = sheet_cols * sheet_rows
        tw, th = 800, 450
        n_sheets = math.ceil(len(rendered) / per_sheet)
        for s in range(n_sheets):
            batch = rendered[s * per_sheet : (s + 1) * per_sheet]
            sheet = Image.new("RGB", (sheet_cols * tw, sheet_rows * th), (242, 242, 245))
            for k, (_, img_p) in enumerate(batch):
                r, c = divmod(k, sheet_cols)
                im = Image.open(img_p).convert("RGB").resize((tw, th), Image.Resampling.LANCZOS)
                sheet.paste(im, (c * tw, r * th))
            sheet_path = out_dir / f"contact_sheet_{s + 1}.png"
            sheet.save(sheet_path)
            outputs.append(sheet_path)
    return outputs


def main() -> None:
    parser = argparse.ArgumentParser(description="Render PPTX slides and contact sheets for visual QA.")
    parser.add_argument("pptx", type=Path, help="Path to input .pptx file")
    parser.add_argument("--out", type=Path, required=True, help="Output directory for PDF, PNGs, and contact sheets")
    parser.add_argument("--dpi", type=int, default=150, help="Render DPI for individual slide PNGs (default: 150)")
    parser.add_argument("--slides", type=str, default="", help="Optional comma-separated 1-based slide numbers")
    parser.add_argument("--soffice", type=str, default=None, help="Optional explicit path to soffice binary")
    args = parser.parse_args()

    slides_filter = {int(x) for x in args.slides.split(",") if x.strip()} if args.slides else None
    pdf_path = convert_pptx_to_pdf(args.pptx, args.out, soffice_exe=args.soffice)
    outputs = render_slides_and_sheets(pdf_path, args.out, dpi=args.dpi, slides_filter=slides_filter)
    print(f"Rendered {len(outputs)} QA artifacts into {args.out}")


if __name__ == "__main__":
    main()
