"""Detect hand-drawn figures on a page, crop them, and OCR their labels into captions."""
import argparse
import base64
import io
import json
import os
import re
import urllib.request
from pathlib import Path

from PIL import Image

DETECT_PROMPT = """这是一页手写笔记。找出页面上所有手绘示意图（坐标图、曲线草图、几何图、流程图、箭头示意图；不含手写文字行、公式和横线纸背景）。
只输出一个 JSON 数组，元素格式：{"desc":"15字以内描述","bbox_2d":[x1,y1,x2,y2]}，坐标为 0-1000 归一化（相对整页左上角）。
没有示意图就输出 []。不要输出任何其他文字。"""

LABEL_PROMPT = """只识别这张图里所有手写或印刷的文字、字母、符号标注（例如 x、y、ε(x)、e^x、1、-1、x₃）。
每行输出一个标注，不要解释，不要描述图形，不要输出标点以外的内容。没有文字就输出空。"""

BASE = os.environ.get("LMSTUDIO_BASE", "http://localhost:1234/v1")


def chat(image: Image.Image, prompt: str, model: str, max_tokens: int) -> str:
    buf = io.BytesIO()
    image.save(buf, format="JPEG", quality=92)
    b64 = base64.b64encode(buf.getvalue()).decode()
    payload = {
        "model": model,
        "temperature": 0.0,
        "max_tokens": max_tokens,
        "messages": [
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt},
                    {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64}"}},
                ],
            }
        ],
    }
    req = urllib.request.Request(
        f"{BASE}/chat/completions",
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=300) as resp:
        data = json.loads(resp.read().decode())
    return data["choices"][0]["message"]["content"]


def parse_boxes(text: str) -> list[dict]:
    m = re.search(r"\[.*\]", text, re.S)
    if not m:
        return []
    try:
        boxes = json.loads(m.group(0))
    except json.JSONDecodeError:
        return []
    out = []
    for b in boxes:
        bb = b.get("bbox_2d")
        if isinstance(bb, list) and len(bb) == 4:
            out.append({"desc": str(b.get("desc", "手绘图")).strip(), "bbox_2d": bb})
    return out


def process(image_path: Path, out_dir: Path, model: str) -> None:
    img = Image.open(image_path).convert("RGB")
    w, h = img.size
    boxes = parse_boxes(chat(img, DETECT_PROMPT, model, 1024))
    out_dir.mkdir(parents=True, exist_ok=True)
    figures = []
    for i, b in enumerate(boxes, 1):
        x1, y1, x2, y2 = b["bbox_2d"]
        pad = 6
        box = (
            max(0, round(x1 / 1000 * w) - pad),
            max(0, round(y1 / 1000 * h) - pad),
            min(w, round(x2 / 1000 * w) + pad),
            min(h, round(y2 / 1000 * h) + pad),
        )
        crop = img.crop(box)
        name = f"{image_path.stem}_fig{i}.png"
        crop.save(out_dir / name)
        labels = [
            ln.strip()
            for ln in chat(crop, LABEL_PROMPT, model, 200).splitlines()
            if ln.strip()
        ]
        figures.append(
            {"file": name, "desc": b["desc"], "labels": labels, "box_px": box}
        )
    meta = out_dir / f"{image_path.stem}.figures.json"
    meta.write_text(json.dumps(figures, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"{image_path.name}: {len(figures)} figures -> {out_dir} ({meta.name})")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("images", nargs="+", type=Path)
    ap.add_argument("--out", type=Path, default=Path("work/assets"))
    ap.add_argument("--model", default="qwen3-vl-8b-instruct")
    args = ap.parse_args()
    for img in args.images:
        process(img, args.out, args.model)


if __name__ == "__main__":
    main()