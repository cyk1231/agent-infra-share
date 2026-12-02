"""Transcribe pages with a GLM vision chat model (default glm-4.6v) using the shared prompt."""
import argparse
import json
import os
import urllib.error
import urllib.request
from pathlib import Path

from .glm_ocr import encode_jpeg, load_env
from .postfix import apply_rules, load_rules
from .recognize import BASE_PROMPT, PROMPT, PROMPT_VERSION


def call_model(image: Path, model: str, api_key: str, base_url: str, prompt: str = PROMPT) -> dict:
    payload = {
        "model": model,
        "temperature": 0.1,
        "max_tokens": 8192,
        "messages": [
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt},
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:image/jpeg;base64,{encode_jpeg(image)}"
                        },
                    },
                ],
            }
        ],
    }
    req = urllib.request.Request(
        base_url.rstrip("/") + "/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=600) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "replace")
        Path("work").mkdir(exist_ok=True)
        Path("work/last_error.json").write_text(body, encoding="utf-8")
        raise SystemExit(f"GLM chat HTTP {e.code}: {body}")


def process(image: Path, model: str, api_key: str, base_url: str, out_dir: Path, prompt: str = PROMPT) -> None:
    data = call_model(image, model, api_key, base_url, prompt)
    text = data["choices"][0]["message"]["content"]
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / f"{image.stem}.raw.md").write_text(text, encoding="utf-8")
    (out_dir / f"{image.stem}.md").write_text(apply_rules(text, load_rules()), encoding="utf-8")
    (out_dir / f"{image.stem}.json").write_text(
        json.dumps(
            {
                "model": data.get("model", model),
                "prompt_version": PROMPT_VERSION,
                "usage": data.get("usage"),
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    print(f"{image.name}: {len(text)} chars, usage={data.get('usage')} -> {out_dir}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("images", nargs="+", type=Path)
    ap.add_argument("--model", default="glm-4.6v")
    ap.add_argument("--out", type=Path, default=Path("work/glm_chat"))
    ap.add_argument("--base-url", default=None)
    ap.add_argument("--no-profile", action="store_true")
    args = ap.parse_args()
    load_env()
    api_key = os.environ.get("GLM_API_KEY", "")
    if not api_key:
        raise SystemExit("GLM_API_KEY not set (put it in .env)")
    base_url = args.base_url or os.environ.get(
        "GLM_BASE_URL", "https://open.bigmodel.cn/api/paas/v4"
    )
    prompt = BASE_PROMPT if args.no_profile else PROMPT
    for img in args.images:
        process(img, args.model, api_key, base_url, args.out, prompt)


if __name__ == "__main__":
    main()