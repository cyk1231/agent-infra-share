"""Turn a faithful transcript into a structured note (second track), preserving facts."""
import argparse
import json
import os
import urllib.error
import urllib.request
from pathlib import Path

from .glm_ocr import load_env

TIDY_PROMPT = """你在把一份手写笔记的忠实转录稿整理成结构化 GitHub Markdown 笔记。

规则：
1. 信息不得丢失：数字、单位、样品编号、公式、人名、专有名词按原样保留；可以修正明显的错别字，但绝不改变事实、数值、型号或编号。
2. 只做结构化：按内容层级加标题（#/##/###）、分段、列表；> [旁注] 的内容并入对应正文并去掉该标记。
3. 公式保持 LaTeX（$...$ 或 $$...$$），符号和下标不得改动。
4. [[FIGURE: 描述]] 和图片引用 ![描述](路径) 原样保留，位置不变，不要改写描述。
5. 不要用 **加粗** 或 *斜体* 做强调；不要自拟原文没有的小标题或概念名。
6. 不要总结、不要扩写、不要添加原文没有的内容。
7. 只输出整理后的 Markdown，不要解释，不要代码围栏。"""


def call_tidy(text: str, model: str, api_key: str, base_url: str) -> dict:
    payload = {
        "model": model,
        "temperature": 0.2,
        "max_tokens": 8192,
        "messages": [
            {"role": "system", "content": TIDY_PROMPT},
            {"role": "user", "content": text},
        ],
    }
    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    req = urllib.request.Request(
        base_url.rstrip("/") + "/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers=headers,
    )
    try:
        with urllib.request.urlopen(req, timeout=300) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "replace")
        Path("work").mkdir(exist_ok=True)
        Path("work/last_error.json").write_text(body, encoding="utf-8")
        raise SystemExit(f"GLM tidy HTTP {e.code}: {body}")


def process(md: Path, model: str, api_key: str, base_url: str, out_dir: Path) -> None:
    data = call_tidy(md.read_text(encoding="utf-8"), model, api_key, base_url)
    text = data["choices"][0]["message"]["content"]
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / md.name).write_text(text, encoding="utf-8")
    (out_dir / f"{md.stem}.json").write_text(
        json.dumps(
            {"model": data.get("model", model), "usage": data.get("usage")},
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    print(f"{md.name}: {len(text)} chars, usage={data.get('usage')} -> {out_dir}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("files", nargs="+", type=Path)
    ap.add_argument("--model", default=None)
    ap.add_argument("--out", type=Path, default=Path("work/notes"))
    ap.add_argument("--base-url", default=None)
    ap.add_argument("--local", action="store_true", help="use LM Studio instead of GLM")
    args = ap.parse_args()
    load_env()
    if args.local:
        api_key = ""
        base_url = args.base_url or "http://localhost:1234/v1"
        model = args.model or "qwen3-vl-8b-instruct"
    else:
        api_key = os.environ.get("GLM_API_KEY", "")
        if not api_key:
            raise SystemExit("GLM_API_KEY not set (put it in .env)")
        base_url = args.base_url or os.environ.get(
            "GLM_BASE_URL", "https://open.bigmodel.cn/api/paas/v4"
        )
        model = args.model or "glm-4.7-flash"
    for md in args.files:
        process(md, model, api_key, base_url, args.out)


if __name__ == "__main__":
    main()