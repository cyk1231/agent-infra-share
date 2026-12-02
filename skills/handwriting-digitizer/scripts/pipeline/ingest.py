"""Render PDF pages to PNG and record ink type (vector vs raster) per page."""
import argparse
import json
import re
from collections import Counter
from pathlib import Path

import pymupdf

VECTOR_MIN_DRAWINGS = 30


def parse_pages(spec: str | None, total: int) -> list[int]:
    if not spec:
        return list(range(total))
    pages: list[int] = []
    for part in spec.split(","):
        part = part.strip()
        if "-" in part:
            lo, hi = part.split("-", 1)
            pages.extend(range(int(lo) - 1, int(hi)))
        elif part:
            pages.append(int(part) - 1)
    return [p for p in pages if 0 <= p < total]


def hex_color(c) -> str | None:
    if not c or len(c) < 3:
        return None
    return "#%02x%02x%02x" % tuple(max(0, min(255, round(v * 255))) for v in c[:3])


def is_ink_color(h: str) -> bool:
    r, g, b = (int(h[i : i + 2], 16) for i in (1, 3, 5))
    return max(r, g, b) > 40 and min(r, g, b) < 235


def ingest_pdf(pdf_path: Path, out_dir: Path, dpi: int, page_spec: str | None) -> None:
    doc = pymupdf.open(pdf_path)
    stem = pdf_path.stem
    out_dir.mkdir(parents=True, exist_ok=True)
    records = []
    for idx in parse_pages(page_spec, len(doc)):
        page = doc[idx]
        drawings = page.get_drawings()
        stroke_colors = Counter()
        for d in drawings:
            for key in ("color", "fill"):
                h = hex_color(d.get(key))
                if h and is_ink_color(h):
                    stroke_colors[h] += 1

        images = page.get_images(full=True)
        img_w = img_h = None
        if images:
            pix = doc.extract_image(images[0][0])
            img_w, img_h = pix["width"], pix["height"]

        img_name = f"{stem}_p{idx + 1:03d}.png"
        zoom = dpi / 72
        page.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom), alpha=False).save(
            str(out_dir / img_name)
        )

        records.append(
            {
                "source": str(pdf_path),
                "page": idx + 1,
                "file": img_name,
                "dpi": dpi,
                "page_pt": [round(page.rect.width, 1), round(page.rect.height, 1)],
                "pixels": [round(page.rect.width * zoom), round(page.rect.height * zoom)],
                "ink_type": "vector" if len(drawings) >= VECTOR_MIN_DRAWINGS else "raster",
                "n_drawings": len(drawings),
                "ink_colors": [c for c, _ in stroke_colors.most_common(5)],
                "n_images": len(images),
                "embedded_image_px": [img_w, img_h],
            }
        )

    manifest = out_dir / f"{stem}.json"
    manifest.write_text(
        json.dumps(records, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    doc.close()
    print(f"{pdf_path.name}: {len(records)} pages -> {out_dir} ({manifest.name})")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("inputs", nargs="+", type=Path)
    ap.add_argument("--out", type=Path, default=Path("work/pages"))
    ap.add_argument("--dpi", type=int, default=300)
    ap.add_argument("--pages", default=None, help="e.g. 1-3,5 (1-based)")
    args = ap.parse_args()
    for pdf in args.inputs:
        ingest_pdf(pdf, args.out, args.dpi, args.pages)


if __name__ == "__main__":
    main()