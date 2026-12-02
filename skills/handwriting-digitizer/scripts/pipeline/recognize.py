"""Transcribe rendered note pages with a vision model served by LM Studio (OpenAI-compatible)."""
import argparse
import base64
import json
import time
import urllib.request
from pathlib import Path

from .postfix import apply_rules, load_rules

PROFILE_PATH = Path(__file__).resolve().parent.parent / "profile" / "handwriting_rules.md"


def _profile_section() -> str:
    if PROFILE_PATH.exists():
        text = PROFILE_PATH.read_text(encoding="utf-8").strip()
        if text:
            return "\n\n## 书写者画像（来自历史校对，优先遵守）\n" + text
    return ""


PROMPT_VERSION = "faithful-v3"

BASE_PROMPT = """你是手写笔记转录器。将整页手写内容按阅读顺序转录为 GitHub Markdown。

规则：
1. 只输出转录结果，不要解释、不要代码围栏、不要前后缀。
2. 保留行结构与缩进层级。彩色大字标题、编号章节用 #/##/### 表示层级；分点用 -；原有编号保持原样（(2) 不许写成 (12)）。
3. 数学公式用 $...$ 或 $$...$$ 的 LaTeX 表示。
4. 人名、术语、英文缩写、数字、单位、样品编号一律按原样转录，不要换算、不要"纠正"。
5. 忽略印刷模板（如 Memo No.、Date、星期栏、横线/方格纸背景）和页码。
6. 页边/页角批注（写在正文左右边缘或角落的小字）必须转录：用 `> [旁注] 内容` 单独一行，插在其对应正文位置附近；无法确定位置时放在页末并注明 [旁注]。
7. 涂改处理：划线删除的内容忽略；插入符（^）或上方补写的内容并入对应位置；替换的字按替换后的读。
8. 无法辨认的字用 [?] 占位；整行无法辨认时输出 <!-- unrecognized line -->。
9. 手绘示意图（坐标图、流程图、箭头图）用单独一行 `[[FIGURE: 描述]]` 标出。描述只写图上可见的坐标轴、曲线形状、标注字符；不确定的地方写「手绘图」即可，不要推断公式。
10. 不要补全、不要续写、不要总结，不要遗漏页边信息。"""

PROMPT = BASE_PROMPT + _profile_section()


def post_json(url: str, payload: dict, timeout: int = 900) -> dict:
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def pick_model(base: str, wanted: str | None) -> str:
    with urllib.request.urlopen(f"{base}/models", timeout=10) as resp:
        models = json.loads(resp.read().decode("utf-8"))["data"]
    ids = [m["id"] for m in models]
    if wanted:
        return wanted
    for m in ids:
        if "vl" in m.lower():
            return m
    return ids[0]


def transcribe(image: Path, base: str, model: str, out_dir: Path, prompt: str = PROMPT) -> None:
    b64 = base64.b64encode(image.read_bytes()).decode()
    payload = {
        "model": model,
        "temperature": 0.0,
        "max_tokens": 8192,
        "messages": [
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt},
                    {
                        "type": "image_url",
                        "image_url": {"url": f"data:image/png;base64,{b64}"},
                    },
                ],
            }
        ],
    }
    t0 = time.time()
    data = post_json(f"{base}/chat/completions", payload)
    elapsed = time.time() - t0
    text = data["choices"][0]["message"]["content"]
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / f"{image.stem}.raw.md").write_text(text, encoding="utf-8")
    rules = load_rules()
    fixed = apply_rules(text, rules)
    md = out_dir / f"{image.stem}.md"
    md.write_text(fixed, encoding="utf-8")
    meta = {
        "image": image.name,
        "model": data.get("model", model),
        "prompt_version": PROMPT_VERSION,
        "postfix_rules": len(rules),
        "latency_s": round(elapsed, 1),
        "usage": data.get("usage"),
        "raw": data,
    }
    (out_dir / f"{image.stem}.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"{image.name}: {elapsed:.0f}s, {len(text)} chars -> {md}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("images", nargs="+", type=Path)
    ap.add_argument("--base", default="http://localhost:1234/v1")
    ap.add_argument("--model", default=None)
    ap.add_argument("--out", type=Path, default=Path("work/transcripts"))
    ap.add_argument("--no-profile", action="store_true", help="disable handwriting profile")
    args = ap.parse_args()
    model = pick_model(args.base, args.model)
    prompt = BASE_PROMPT if args.no_profile else PROMPT
    for img in args.images:
        transcribe(img, args.base, model, args.out, prompt)


if __name__ == "__main__":
    main()