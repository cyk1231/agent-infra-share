"""Transcribe pages with GLM-OCR (layout_parsing API) and crop detected figure regions."""
import argparse
import base64
import io
import json
import os
import urllib.error
import urllib.request
from pathlib import Path

from PIL import Image

API_URL = "https://open.bigmodel.cn/api/paas/v4/layout_parsing"


def load_env(path: Path = Path(".env")) -> None:
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def encode_jpeg(path: Path) -> str:
    img = Image.open(path).convert("RGB")
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=92)
    return base64.b64encode(buf.getvalue()).decode()


def request_parse(image: Path, api_key: str, base_url: str) -> dict:
    payload = {
        "model": "glm-ocr",
        "file": f"data:image/jpeg;base64,{encode_jpeg(image)}",
    }
    req = urllib.request.Request(
        base_url.rstrip("/") + "/layout_parsing",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=300) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "replace")
        Path("work").mkdir(exist_ok=True)
        Path("work/last_error.json").write_text(body, encoding="utf-8")
        raise SystemExit(f"GLM-OCR HTTP {e.code}: {body}")


def crop_figures(image: Path, layout_details: list, out_dir: Path, stem: str) -> list[dict]:
    img = Image.open(image)
    w, h = img.size
    figures = []
    n = 0
    for page_blocks in layout_details or []:
        for block in page_blocks:
            if block.get("label") != "image" or not block.get("bbox_2d"):
                continue
            x1, y1, x2, y2 = block["bbox_2d"]
            box = (round(x1 * w), round(y1 * h), round(x2 * w), round(y2 * h))
            n += 1
            out = out_dir / f"{stem}_fig{n}.png"
            out_dir.mkdir(parents=True, exist_ok=True)
            img.crop(box).save(out)
            figures.append(
                {
                    "file": out.name,
                    "bbox_2d": block["bbox_2d"],
                    "content": block.get("content"),
                    "page_px": [w, h],
                }
            )
    return figures


def process(image: Path, api_key: str, base_url: str, out_dir: Path) -> None:
    resp = request_parse(image, api_key, base_url)
    out_dir.mkdir(parents=True, exist_ok=True)
    md = resp.get("md_results", "")
    (out_dir / f"{image.stem}.md").write_text(md, encoding="utf-8")
    figures = crop_figures(
        image, resp.get("layout_details", []), out_dir / "assets", image.stem
    )
    meta = {
        "image": image.name,
        "model": resp.get("model"),
        "usage": resp.get("usage"),
        "figures": figures,
        "layout_details": resp.get("layout_details"),
        "request_id": resp.get("request_id"),
    }
    (out_dir / f"{image.stem}.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"{image.name}: {len(md)} chars, {len(figures)} figures -> {out_dir}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("images", nargs="+", type=Path)
    ap.add_argument("--out", type=Path, default=Path("work/glm"))
    ap.add_argument("--base-url", default=None)
    args = ap.parse_args()
    load_env()
    api_key = os.environ.get("GLM_API_KEY", "")
    if not api_key:
        raise SystemExit("GLM_API_KEY not set (put it in .env)")
    base_url = args.base_url or os.environ.get(
        "GLM_BASE_URL", "https://open.bigmodel.cn/api/paas/v4"
    )
    for img in args.images:
        process(img, api_key, base_url, args.out)


if __name__ == "__main__":
    main()