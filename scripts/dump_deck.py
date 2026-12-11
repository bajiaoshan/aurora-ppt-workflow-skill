"""Inspect a PPTX deck: print slide count, titles, z-order shapes, coordinates, fonts, and colors."""

from __future__ import annotations

import argparse
from pathlib import Path

from pptx import Presentation


def dump_deck(pptx_path: Path, slides_filter: set[int] | None = None, include_non_text: bool = False) -> str:
    prs = Presentation(str(pptx_path))
    lines = [
        f"File: {pptx_path}",
        f"Slide size: {prs.slide_width.inches:.3f} x {prs.slide_height.inches:.3f} in",
        f"Total slides: {len(prs.slides)}",
    ]

    for s_idx, slide in enumerate(prs.slides, 1):
        if slides_filter and s_idx not in slides_filter:
            continue
        lines.append(f"\n=== SLIDE {s_idx:02d} ({len(slide.shapes)} shapes) ===")
        for idx, sh in enumerate(slide.shapes):
            pos = f"({sh.left/914400:.2f},{sh.top/914400:.2f} {sh.width/914400:.2f}x{sh.height/914400:.2f})"
            if sh.has_text_frame:
                runs = []
                for p in sh.text_frame.paragraphs:
                    for r in p.runs:
                        if not r.text:
                            continue
                        fn = r.font.name
                        fs = round(r.font.size.pt, 1) if r.font.size else None
                        fb = r.font.bold
                        fc = str(r.font.color.rgb) if (r.font.color and r.font.color.type == 1) else None
                        runs.append(f"({fn}/{fs}pt/b={fb}/#{fc})")
                text = sh.text_frame.text.strip().replace("\n", " | ")
                if text or include_non_text:
                    style = " ".join(dict.fromkeys(runs))[:90]
                    lines.append(f"  [{idx:2d}] {sh.name:24s} t={int(sh.shape_type):2d} {pos} {style} :: {text}")
            elif include_non_text:
                extra = ""
                if sh.shape_type == 13:
                    extra = f"img={sh.image.size}.{sh.image.ext}"
                lines.append(f"  [{idx:2d}] {sh.name:24s} t={int(sh.shape_type):2d} {pos} {extra}")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="Dump PPTX slide shapes, typography, and colors.")
    parser.add_argument("pptx", type=Path, help="Path to input .pptx file")
    parser.add_argument("--slides", type=str, default="", help="Comma-separated 1-based slide numbers (e.g. 2,6,14)")
    parser.add_argument("--all-shapes", action="store_true", help="Include pictures and non-text shapes")
    parser.add_argument("--out", type=Path, default=None, help="Optional UTF-8 output file path")
    args = parser.parse_args()

    slides_filter = {int(x) for x in args.slides.split(",") if x.strip()} if args.slides else None
    report = dump_deck(args.pptx, slides_filter=slides_filter, include_non_text=args.all_shapes)

    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(report, encoding="utf-8")
        print(f"Wrote audit dump to {args.out} ({len(report.splitlines())} lines)")
    else:
        print(report)


if __name__ == "__main__":
    main()
