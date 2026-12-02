"""Fetch Bilibili video metadata and optional subtitles.

Usage:
  python bili_meta.py BV13rWn6uEzZ --out work/EP10-1
  python bili_meta.py https://www.bilibili.com/video/BV13rWn6uEzZ --out work/EP10-1 --download-subs
"""
import argparse
import json
import re
import sys
from pathlib import Path

import requests

VIEW = "https://api.bilibili.com/x/web-interface/view"
PLAYER = "https://api.bilibili.com/x/player/v2"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36"


def bvid_of(value: str) -> str:
    m = re.search(r"BV[0-9A-Za-z]{10}", value)
    if not m:
        raise SystemExit(f"ERROR: cannot find BV id in {value!r}")
    return m.group(0)


def get_json(session, url, params, referer):
    r = session.get(url, params=params, headers={"User-Agent": UA, "Referer": referer}, timeout=30)
    r.raise_for_status()
    data = r.json()
    if data.get("code") != 0:
        raise SystemExit(f"ERROR: bilibili code={data.get('code')} message={data.get('message')}")
    return data["data"]


def srt_time(seconds: float) -> str:
    ms = int(round(float(seconds) * 1000))
    h, ms = divmod(ms, 3600_000)
    m, ms = divmod(ms, 60_000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def save_subtitle(session, url: str, out_dir: Path, bvid: str, lan: str):
    if url.startswith("//"):
        url = "https:" + url
    r = session.get(url, headers={"User-Agent": UA, "Referer": f"https://www.bilibili.com/video/{bvid}"}, timeout=30)
    r.raise_for_status()
    body = r.json().get("body") or []
    lines, srt = [], []
    for i, item in enumerate(body, 1):
        text = str(item.get("content") or "").strip()
        if not text:
            continue
        start, end = item.get("from", 0), item.get("to", 0)
        lines.append(text)
        srt.append(f"{i}\n{srt_time(start)} --> {srt_time(end)}\n{text}\n")
    safe_lan = re.sub(r"[^0-9A-Za-z_-]+", "_", lan) or "sub"
    txt_path = out_dir / f"{bvid}.{safe_lan}.txt"
    srt_path = out_dir / f"{bvid}.{safe_lan}.srt"
    txt_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    srt_path.write_text("\n".join(srt), encoding="utf-8")
    return str(txt_path), str(srt_path), len(lines)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("video", help="BVID or Bilibili URL")
    ap.add_argument("--out", required=True, help="output directory")
    ap.add_argument("--page", type=int, default=1, help="1-based page for multi-part videos")
    ap.add_argument("--cookie", default="", help="raw Cookie header for login-only subtitles")
    ap.add_argument("--download-subs", action="store_true")
    args = ap.parse_args()

    bvid = bvid_of(args.video)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    session = requests.Session()
    if args.cookie:
        session.headers["Cookie"] = args.cookie
    referer = f"https://www.bilibili.com/video/{bvid}"

    view = get_json(session, VIEW, {"bvid": bvid}, referer)
    pages = view.get("pages") or []
    if args.page < 1 or (pages and args.page > len(pages)):
        raise SystemExit(f"ERROR: page {args.page} out of range (1..{len(pages)})")
    page = pages[args.page - 1] if pages else {}
    cid = page.get("cid") or view.get("cid")
    title = view.get("title") or ""
    part = page.get("part") or ""
    if part and len(pages) > 1:
        title = f"{title} / P{args.page} {part}"

    player = get_json(session, PLAYER, {"bvid": bvid, "cid": cid}, referer)
    subtitle_block = (player.get("subtitle") or {})
    subs = subtitle_block.get("subtitles") or []
    sub_rows = []
    if args.download_subs and subs:
        sub_dir = out / "subtitles"
        sub_dir.mkdir(exist_ok=True)
        for sub in subs:
            lan = str(sub.get("lan") or "sub")
            url = str(sub.get("subtitle_url") or "")
            if not url:
                continue
            try:
                txt, srt, n = save_subtitle(session, url, sub_dir, bvid, lan)
                sub_rows.append({**sub, "saved_txt": txt, "saved_srt": srt, "lines": n})
            except Exception as exc:
                sub_rows.append({**sub, "error": f"{type(exc).__name__}: {exc}"})
    else:
        sub_rows = subs

    meta = {
        "bvid": bvid,
        "aid": view.get("aid"),
        "title": title,
        "owner": (view.get("owner") or {}).get("name"),
        "duration_seconds": page.get("duration") or view.get("duration"),
        "pubdate": view.get("pubdate"),
        "cid": cid,
        "page": args.page,
        "pages": len(pages) or 1,
        "desc": view.get("desc") or "",
        "subtitles": sub_rows,
    }
    meta_path = out / f"{bvid}.meta.json"
    meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"BVID {bvid}")
    print(f"TITLE {title}")
    print(f"DURATION {meta['duration_seconds']}s  CID {cid}  PAGES {meta['pages']}")
    print(f"META {meta_path}")
    if sub_rows:
        print(f"SUBTITLES {len(sub_rows)}")
        for sub in sub_rows:
            print(f"  {sub.get('lan')} {sub.get('lan_doc','')} {sub.get('saved_txt') or sub.get('subtitle_url','')}")
        print("NEXT use_subtitles_or_transcribe")
    else:
        print("SUBTITLES none")
        print("NEXT download_audio_then_transcribe")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        raise SystemExit(130)
    except SystemExit:
        raise
    except Exception as exc:
        print(f"ERROR: {type(exc).__name__}: {exc}", file=sys.stderr)
        raise SystemExit(1)