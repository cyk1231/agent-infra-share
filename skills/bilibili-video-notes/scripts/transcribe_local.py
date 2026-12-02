"""Local chunked Whisper transcription for Bilibili video audio.

The local Foundry Local Whisper runtime handles one 30-second window per
request. This script chunks a 16 kHz mono WAV (29 s window, 27 s hop), runs
each chunk through AudioSession, stitches overlaps, and writes UTF-8 raw and
simplified transcripts plus a per-chunk JSONL log.

Usage:
  python transcribe_local.py work/audio/BV13rWn6uEzZ.wav --out work/txt/BV13rWn6uEzZ
  python transcribe_local.py audio.wav --model-dir "C:/.../openai-whisper-small-generic-cpu-4/v4"
"""
import argparse
import json
import os
import re
import sys
import wave
from pathlib import Path

WINDOW_S = 29.0
HOP_S = 27.0


def discover_model_dir(explicit: str = "") -> Path:
    if explicit:
        p = Path(explicit)
        if not (p / "genai_config.json").is_file():
            raise SystemExit(f"ERROR: no genai_config.json in {p}")
        return p
    roots = []
    for env in ("APPDATA", "LOCALAPPDATA"):
        base = os.environ.get(env)
        if base:
            roots.append(Path(base) / "OpenLess" / "models" / "foundry-local")
    roots += [Path.home() / ".foundry-local" / "models", Path.home() / ".cache" / "foundry-local" / "models"]
    found = []
    for root in roots:
        if not root.is_dir():
            continue
        for cfg in root.rglob("genai_config.json"):
            try:
                data = json.loads(cfg.read_text(encoding="utf-8"))
            except Exception:
                continue
            if (data.get("model") or {}).get("type") == "whisper":
                found.append(cfg.parent)
    if not found:
        raise SystemExit(
            "ERROR: no local Whisper model found. Pass --model-dir to a directory containing "
            "genai_config.json, or install one in Foundry Local/OpenLess."
        )
    def rank(p: Path):
        s = str(p).lower()
        # Prefer the small model for chunked CPU transcription; allow large via --model-dir.
        if "whisper-small" in s:
            tier = 0
        elif "large-v3-turbo" in s:
            tier = 1
        else:
            tier = 2
        return (tier, -p.stat().st_mtime)

    found.sort(key=rank)
    return found[0]


def read_wav(path: Path):
    with wave.open(str(path), "rb") as w:
        if w.getsampwidth() != 2 or w.getnchannels() != 1:
            raise SystemExit(f"ERROR: expected mono 16-bit WAV: {path}")
        rate = w.getframerate()
        frames = w.readframes(w.getnframes())
    return rate, frames


def write_chunk(path: Path, rate: int, frames: bytes) -> None:
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(frames)


_CONVERTER = None


def _t2s(text: str) -> str:
    global _CONVERTER
    if _CONVERTER is None:
        try:
            from opencc import OpenCC

            _CONVERTER = OpenCC("t2s")
        except ImportError:
            _CONVERTER = False
    return _CONVERTER.convert(text) if _CONVERTER else text


def stitch(acc: str, text: str) -> str:
    text = (text or "").strip()
    if not text:
        return acc
    if not acc:
        return text
    a, b = _t2s(acc), _t2s(text)
    if len(a) != len(acc) or len(b) != len(text):
        a, b = acc, text
    limit = min(40, len(a), len(b))
    for n in range(limit, 3, -1):
        if a[-n:] == b[:n]:
            # t2s is character-for-character for the overlap terms we use here.
            return acc + text[n:]
    return acc + text


def collapse_repeats(text: str) -> str:
    # Conservative: only collapse an exact 4-30 char phrase repeated 3+ times.
    return re.sub(r"(.{4,30}?)\1{2,}", r"\1", text)


def transcribe_chunk(session, chunk: Path, language: str) -> str:
    from foundry_local_sdk import AudioItem, Request, RequestOptions, SpeechResultItem, TextItem

    req = Request()
    req.add_item(AudioItem.from_uri(str(chunk.resolve()), "wav"))
    if language:
        req.set_options(RequestOptions(additional_options={"language": language}))
    speech, texts = [], []
    with session.process_request(req) as resp:
        for item in resp:
            if isinstance(item, SpeechResultItem):
                speech.append(item.text or "")
            elif isinstance(item, TextItem):
                texts.append(item.text or "")
    return "".join(speech if speech else texts).strip()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("audio")
    ap.add_argument("--out", default="", help="output path prefix; .txt/_simp.txt/_chunks.jsonl are appended")
    ap.add_argument("--model-dir", default="")
    ap.add_argument("--language", default="zh")
    ap.add_argument("--work-dir", default=str(Path.home() / ".cache" / "bilibili-video-notes" / "asr"))
    ap.add_argument("--window", type=float, default=WINDOW_S)
    ap.add_argument("--hop", type=float, default=HOP_S)
    ap.add_argument("--no-opencc", action="store_true")
    ap.add_argument("--clean-repeats", action="store_true")
    args = ap.parse_args()

    audio = Path(args.audio)
    if not audio.is_file():
        raise SystemExit(f"ERROR: missing audio: {audio}")
    try:
        from foundry_local_sdk import (
            AudioSession,
            CatalogType,
            Configuration,
            FoundryLocalManager,
            LogLevel,
            ModelInfoBuilder,
        )
    except ImportError:
        raise SystemExit("ERROR: foundry-local-sdk not installed. pip install foundry-local-sdk")

    model_dir = discover_model_dir(args.model_dir)
    work = Path(args.work_dir)
    for name in ("data", "models", "logs", "chunks"):
        (work / name).mkdir(parents=True, exist_ok=True)

    rate, frames = read_wav(audio)
    total_s = len(frames) / 2 / rate
    print(f"AUDIO {audio} duration={total_s:.1f}s rate={rate}", flush=True)
    print(f"MODEL_DIR {model_dir}", flush=True)

    config = Configuration(
        app_name="bili-video-notes",
        app_data_dir=str(work / "data"),
        model_cache_dir=str(work / "models"),
        logs_dir=str(work / "logs"),
        log_level=LogLevel.WARNING,
    )
    FoundryLocalManager(config)
    manager = FoundryLocalManager.instance
    local = manager.get_catalog(CatalogType.LOCAL)
    model_id = "bili-whisper-local:4"
    model = local.get_model_variant(model_id)
    if model is not None:
        try:
            current = Path(model.get_path()).resolve()
        except Exception:
            current = None
        if current is not None and current != model_dir.resolve():
            local.unregister_model(model_id)
            model = None
    if model is None:
        meta = (
            ModelInfoBuilder()
            .set_string_property("task", "automatic-speech-recognition")
            .set_string_property("display_name", "Whisper Small (local)")
        )
        model = local.register_model(str(model_dir), model_id, meta)
    print(f"MODEL {model.id} cached={model.is_cached}", flush=True)
    model.load()

    acc = ""
    rows = []
    start, index = 0.0, 0
    with AudioSession(model) as session:
        while start < total_s:
            end = min(start + args.window, total_s)
            a, b = int(start * rate), int(end * rate)
            chunk = work / "chunks" / f"{audio.stem}_{index:03d}.wav"
            write_chunk(chunk, rate, frames[a * 2 : b * 2])
            text = transcribe_chunk(session, chunk, args.language)
            before = len(acc)
            acc = stitch(acc, text)
            rows.append({"index": index, "start": round(start, 2), "end": round(end, 2),
                         "text": text, "added": len(acc) - before})
            print(f"CHUNK {index:02d} {start:6.1f}-{end:6.1f}s +{len(acc)-before:3d} chars", flush=True)
            if end >= total_s:
                break
            start += args.hop
            index += 1

    if args.clean_repeats:
        acc = collapse_repeats(acc)
    out = Path(args.out) if args.out else audio.with_suffix("")
    out.parent.mkdir(parents=True, exist_ok=True)
    raw_path = out.with_name(out.name + ".txt")
    raw_path.write_text(acc + "\n", encoding="utf-8")
    simp_path = raw_path.with_name(raw_path.stem + "_simp.txt")
    if args.no_opencc:
        simp = acc
    else:
        try:
            from opencc import OpenCC

            simp = OpenCC("t2s").convert(acc)
        except ImportError:
            simp = acc
    simp_path.write_text(simp + "\n", encoding="utf-8")
    log_path = raw_path.with_name(raw_path.stem + "_chunks.jsonl")
    log_path.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n", encoding="utf-8")
    summary = {
        "audio": str(audio),
        "duration_s": round(total_s, 2),
        "chunks": len(rows),
        "chars_raw": len(acc),
        "chars_simp": len(simp),
        "raw": str(raw_path),
        "simp": str(simp_path),
        "chunks_log": str(log_path),
    }
    print("RESULT " + json.dumps(summary, ensure_ascii=False), flush=True)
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