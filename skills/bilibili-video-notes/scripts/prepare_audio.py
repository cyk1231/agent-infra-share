"""Download Bilibili audio with yt-dlp and convert to 16 kHz mono WAV.

Usage:
  python prepare_audio.py BV13rWn6uEzZ --out work/audio
  python prepare_audio.py "https://www.bilibili.com/video/BV13rWn6uEzZ?p=2" --out work/audio
"""
import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path


def normalize_input(value: str) -> str:
    if value.startswith("http://") or value.startswith("https://"):
        return value
    m = re.search(r"BV[0-9A-Za-z]{10}", value)
    if not m:
        raise SystemExit(f"ERROR: cannot find BV id in {value!r}")
    return f"https://www.bilibili.com/video/{m.group(0)}"


def ffmpeg_exe() -> str:
    try:
        from imageio_ffmpeg import get_ffmpeg_exe

        return get_ffmpeg_exe()
    except Exception:
        exe = shutil.which("ffmpeg")
        if not exe:
            raise SystemExit("ERROR: ffmpeg not found. pip install imageio-ffmpeg")
        return exe


def downloaded_path(info: dict, ydl) -> Path:
    for item in info.get("requested_downloads") or []:
        path = item.get("filepath") or item.get("_filename")
        if path and Path(path).exists():
            return Path(path)
    path = Path(ydl.prepare_filename(info))
    if path.exists():
        return path
    raise SystemExit(f"ERROR: downloaded file not found for {info.get('id')}")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("videos", nargs="+", help="BVIDs or Bilibili URLs")
    ap.add_argument("--out", required=True)
    ap.add_argument("--cookies", default="", help="Netscape cookie file for login-only videos")
    ap.add_argument("--format", default="bestaudio[ext=m4a]/bestaudio/best")
    ap.add_argument("--json-out", default="")
    args = ap.parse_args()

    try:
        import yt_dlp
    except ImportError:
        raise SystemExit("ERROR: yt-dlp not installed. pip install yt-dlp")

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    ffmpeg = ffmpeg_exe()
    results = []

    for video in args.videos:
        url = normalize_input(video)
        opts = {
            "format": args.format,
            "outtmpl": str(out / "%(id)s.%(ext)s"),
            "noplaylist": True,
            "quiet": True,
            "no_warnings": True,
            "noprogress": True,
            "retries": 3,
            "fragment_retries": 3,
        }
        if args.cookies:
            opts["cookiefile"] = args.cookies
        print(f"DOWNLOAD {url}", flush=True)
        try:
            with yt_dlp.YoutubeDL(opts) as ydl:
                info = ydl.extract_info(url, download=True)
                if info.get("_type") == "playlist":
                    info = (info.get("entries") or [{}])[0]
                src = downloaded_path(info, ydl)
        except Exception as exc:
            print(f"ERROR: download failed for {video}: {type(exc).__name__}: {exc}", file=sys.stderr)
            continue

        dst = out / f"{info.get('id') or src.stem}.wav"
        cmd = [ffmpeg, "-y", "-loglevel", "error", "-i", str(src), "-ar", "16000", "-ac", "1", str(dst)]
        proc = subprocess.run(cmd, capture_output=True, text=True)
        if proc.returncode != 0:
            print(f"ERROR: ffmpeg failed: {proc.stderr[-500:]}", file=sys.stderr)
            continue
        row = {
            "input": video,
            "url": url,
            "id": info.get("id"),
            "title": info.get("title"),
            "duration": info.get("duration"),
            "source": str(src),
            "wav": str(dst),
        }
        results.append(row)
        print(f"AUDIO_READY {dst}  duration={info.get('duration')}s", flush=True)

    if args.json_out:
        Path(args.json_out).write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    if not results:
        return 1
    print(f"DONE {len(results)}")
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