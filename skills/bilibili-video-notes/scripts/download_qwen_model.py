"""Download the transcribe.cpp Qwen3-ASR 1.7B Q8_0 GGUF into the local cache.

Usage:
  python download_qwen_model.py
  python download_qwen_model.py --out "D:/models/Qwen3-ASR-1.7B-Q8_0.gguf"
"""
import argparse
import json
import os
import sys
import time
from pathlib import Path

import requests

URL = (
    "https://hf-mirror.com/handy-computer/Qwen3-ASR-1.7B-gguf/"
    "resolve/main/Qwen3-ASR-1.7B-Q8_0.gguf"
)


def default_base() -> Path:
    preferred = Path("D:/models/bilibili-video-notes")
    if Path("D:/").exists():
        return preferred
    return Path.home() / ".cache" / "bilibili-video-notes"


DEFAULT_OUT = (
    default_base() / "qwen3-asr-1.7b" / "Qwen3-ASR-1.7B-Q8_0.gguf"
)


def remote_size(url: str, retries: int = 5):
    for i in range(retries):
        try:
            r = requests.head(url, allow_redirects=True, timeout=60)
            if r.status_code == 200:
                n = r.headers.get("Content-Length")
                return int(n) if n else None
        except requests.RequestException:
            pass
        time.sleep(2 * (i + 1))
    return None


def download(url: str, out: Path, retries: int = 5) -> int:
    out.parent.mkdir(parents=True, exist_ok=True)
    expected = remote_size(url)
    if out.exists() and expected and out.stat().st_size == expected:
        print(f"ALREADY {out} bytes={expected}", flush=True)
        return 0
    part = out.with_suffix(out.suffix + ".part")
    for attempt in range(retries):
        have = part.stat().st_size if part.exists() else 0
        headers = {"Range": f"bytes={have}-"} if have else {}
        try:
            with requests.get(url, headers=headers, stream=True, timeout=(30, 300), allow_redirects=True) as r:
                if r.status_code == 416 and expected and have == expected:
                    part.replace(out)
                    print(f"DONE {out} bytes={have}", flush=True)
                    return 0
                if r.status_code not in (200, 206):
                    raise RuntimeError(f"HTTP {r.status_code}: {r.text[:200]}")
                if r.status_code == 200 and have:
                    have = 0
                    mode = "wb"
                else:
                    mode = "ab"
                total = expected or (have + int(r.headers.get("Content-Length") or 0))
                done = have
                last_pct = -1
                with open(part, mode) as f:
                    for chunk in r.iter_content(chunk_size=1024 * 1024):
                        if not chunk:
                            continue
                        f.write(chunk)
                        done += len(chunk)
                        if total:
                            pct = done * 100 / total
                            band = int(pct) // 5
                            if band != last_pct:
                                last_pct = band
                                print(f"PROGRESS {pct:5.1f}% {done}/{total}", flush=True)
            if expected and part.stat().st_size != expected:
                raise RuntimeError(f"size mismatch: {part.stat().st_size} != {expected}")
            part.replace(out)
            print(f"DONE {out} bytes={out.stat().st_size}", flush=True)
            return 0
        except Exception as exc:
            print(f"RETRY {attempt + 1}/{retries} {type(exc).__name__}: {exc}", file=sys.stderr, flush=True)
            time.sleep(3 * (attempt + 1))
    return 1


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(DEFAULT_OUT))
    ap.add_argument("--url", default=URL)
    args = ap.parse_args()
    out = Path(args.out).expanduser()
    rc = download(args.url, out)
    if rc == 0:
        print(json.dumps({"model": str(out), "bytes": out.stat().st_size}, ensure_ascii=False))
    return rc


if __name__ == "__main__":
    raise SystemExit(main())