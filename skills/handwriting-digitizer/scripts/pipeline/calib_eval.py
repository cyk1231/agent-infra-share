"""Score the filled calibration sheet: crop ink per row, OCR each crop, compare with labels."""
import argparse
import json
import re
import sys
import unicodedata
from pathlib import Path

import pymupdf
from PIL import Image

from .figures import chat

DOC = Path("calibration/校准表-已填写.pdf")
LABELS = Path("calibration/labels.json")
CROPS = Path("calibration/crops")
OCR_PROMPT = """这是一格手写内容（来自一张校准表）。只按原样转录其中所有手写字符、数字和符号，保持原有顺序。
不要解释、不要补全、不要输出任何额外文字。"""


def is_ink(d: dict) -> bool:
    c = d.get("color") or d.get("fill")
    if not c:
        return False
    return max(c) < 0.25


def cluster_rows(rects: list[pymupdf.Rect], gap: float = 4.0) -> list[pymupdf.Rect]:
    if not rects:
        return []
    rects = sorted(rects, key=lambda r: r.y0)
    clusters = [pymupdf.Rect(rects[0])]
    for r in rects[1:]:
        if r.y0 <= clusters[-1].y1 + gap:
            clusters[-1] |= r
        else:
            clusters.append(pymupdf.Rect(r))
    return clusters


def find_row_numbers(page: pymupdf.Page) -> list[tuple[int, float]]:
    out = []
    for w in page.get_text("words"):
        x0, y0, x1, y1, text = w[0], w[1], w[2], w[3], w[4]
        if x0 < 50 and re.fullmatch(r"\d{1,2}", text):
            out.append((int(text), (y0 + y1) / 2))
    return out


def normalize(text: str) -> str:
    text = unicodedata.normalize("NFKC", text)
    text = text.replace("−", "-").replace("～", "~").replace("﹣", "-")
    text = text.replace("^", "").replace("{", "").replace("}", "")
    return re.sub(r"\s+", "", text)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--extract-only", action="store_true")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--model", default="qwen3-vl-8b-instruct")
    ap.add_argument("--out", type=Path, default=Path("calibration/results"))
    args = ap.parse_args()

    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    labels = json.loads(LABELS.read_text(encoding="utf-8"))
    items = {it["id"]: it for it in labels["items"]}
    doc = pymupdf.open(DOC)
    CROPS.mkdir(parents=True, exist_ok=True)

    crops: dict[int, Path] = {}
    for pno, page in enumerate(doc, 1):
        numbers = dict(find_row_numbers(page))
        if not numbers:
            continue
        lo, hi = min(numbers.values()) - 35, max(numbers.values()) + 35
        ink = [d["rect"] for d in page.get_drawings() if is_ink(d)]
        clusters = cluster_rows([r for r in ink if r.y1 > lo and r.y0 < hi])
        for rect in clusters:
            cy = (rect.y0 + rect.y1) / 2
            nearest = min(numbers.items(), key=lambda kv: abs(kv[1] - cy), default=None)
            if not nearest or abs(nearest[1] - cy) > 20:
                print(f"p{pno}: unmatched ink at y={cy:.0f} {rect}")
                continue
            iid = nearest[0]
            clip = pymupdf.Rect(rect.x0 - 6, rect.y0 - 5, rect.x1 + 6, rect.y1 + 5) & page.rect
            path = CROPS / f"{iid:02d}.png"
            page.get_pixmap(matrix=pymupdf.Matrix(4, 4), clip=clip).save(path)
            img = Image.open(path).convert("L")
            img = img.point(lambda v: 0 if v < 110 else 255)
            img.save(path)
            crops.setdefault(iid, path)
    doc.close()
    missing = sorted(set(items) - set(crops))
    print(f"crops: {len(crops)}/{len(items)}, missing: {missing}")
    if args.extract_only:
        return
    todo = sorted(crops)[: args.limit] if args.limit else sorted(crops)
    results = []
    (Path("calibration/results")).mkdir(parents=True, exist_ok=True)
    raw_path = Path("calibration/results/ocr_raw.jsonl")
    if raw_path.exists():
        raw_path.unlink()
    for iid in todo:
        img = Image.open(crops[iid]).convert("RGB")
        pred = chat(img, OCR_PROMPT, args.model, 200).strip().replace("\n", " ")
        exp = items[iid]["text"]
        n_pred, n_exp = normalize(pred), normalize(exp)
        if n_exp and n_exp in n_pred:
            rate = 0.0
        else:
            from rapidfuzz.distance import Levenshtein

            rate = Levenshtein.distance(n_pred, n_exp) / max(1, len(n_exp))
        results.append(
            {
                "id": iid,
                "category": items[iid]["category"],
                "expected": exp,
                "pred": pred,
                "cer": round(rate, 3),
            }
        )
        with raw_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps({"id": iid, "pred": pred, "expected": exp}, ensure_ascii=False) + "\n")
        print(f"{iid:02d} cer={rate:.0%}  [{pred}]  exp=[{exp}]")

    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "results.json").write_text(
        json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    ok = [r for r in results if r["cer"] <= 0.05]
    near = [r for r in results if 0.05 < r["cer"] <= 0.2]
    print(f"\nscored {len(results)}: exact/near-exact {len(ok)}, near {len(near)}, fail {len(results)-len(ok)-len(near)}")


if __name__ == "__main__":
    main()