---
name: bilibili-video-notes
description: Extract, transcribe, and summarize Bilibili videos into structured Chinese knowledge notes. Use when the user gives a Bilibili URL/BVID, asks to download audio or subtitles, run local Qwen3-ASR/Whisper, transcribe a Chinese video or series, or turn video content into notes.
argument-hint: "<BVID or URL> [--out DIR] [--language zh]"
---

# Bilibili Video Notes

## Overview

Turn a Bilibili video (or series) into a verified transcript and a structured knowledge note, local-first. Check for subtitles first; if none, download audio and transcribe with the best available local backend: **Qwen3-ASR 0.6B (GGUF, transcribe.cpp) when SpeakMore is installed**, otherwise **Foundry Local Whisper-small**. Both backends must be chunked (29 s window / 27 s hop); full-length Qwen decoding degrades on long Chinese lectures. Keep raw and simplified transcripts, then summarize with explicit uncertainty markers.

For audio-only transcription without Bilibili metadata or note-taking, use the global `audio-to-transcript` skill (`%USERPROFILE%\.qoder-cn\skillsudio-to-transcript`).

## Prerequisites

- Windows with Python 3.12. Use a dedicated venv such as `asr-env`; use an isolated virtual environment.
- Install: `pip install -r .qoder/skills/bilibili-video-notes/requirements.txt`.
- **Preferred backend: Qwen3-ASR (Q8_0 GGUF)**. If SpeakMore is installed, it supplies the 0.6B model and the `transcribe-cpp` runtime; Node.js 22+ is required. The script auto-discovers `<SpeakMore install dir>\.speakmore`, `%USERPROFILE%\.speakmore`, `%USERPROFILE%\.cache\bilibili-video-notes`, `~/.cache/bilibili-video-notes/models`, and `./models`. A 1.7B accuracy model is optional: `python scripts/download_qwen_model.py` downloads the official transcribe.cpp Q8_0 (~2.18 GB) to `%USERPROFILE%\.cache\bilibili-video-notes\qwen3-asr-1.7b` (on a machine without `D:`, it falls back to `~/.cache/bilibili-video-notes`); auto-discovery then prefers 1.7B over 0.6B. Pass `--model` to force a specific GGUF.
- **Fallback backend: Foundry Local Whisper-small**. The scripts auto-discover the OpenLess path:
  `%APPDATA%\OpenLess\models\foundry-local\Microsoft\openai-whisper-small-generic-cpu-4\v4`.
  If your weights live elsewhere, pass `--model-dir`.
  If discovery fails, pass `--model-dir`.
- `imageio-ffmpeg` supplies ffmpeg; `opencc-python-reimplemented` supplies traditional-to-simplified conversion for the Whisper path.

## Quick Start

Work in a per-video directory, for example `work/BV13rWn6uEzZ/`.

```bash
# 1. Metadata + subtitle check (download subtitles when present)
python .qoder/skills/bilibili-video-notes/scripts/bili_meta.py BV13rWn6uEzZ \
  --out work/BV13rWn6uEzZ --download-subs

# 2a. If SUBTITLES is non-empty: use the saved .txt/.srt, skip ASR.
# 2b. Otherwise download audio and convert to 16 kHz mono WAV
python .qoder/skills/bilibili-video-notes/scripts/prepare_audio.py BV13rWn6uEzZ \
  --out work/BV13rWn6uEzZ/audio

# 3a. Preferred: Qwen3-ASR 0.6B via SpeakMore/transcribe.cpp (chunked 29/27)
node .qoder/skills/bilibili-video-notes/scripts/transcribe_qwen.mjs \
  work/BV13rWn6uEzZ/audio/BV13rWn6uEzZ.wav \
  --out work/BV13rWn6uEzZ/txt/BV13rWn6uEzZ

# 3b. Fallback: Foundry Local Whisper-small (chunked 29/27)
python .qoder/skills/bilibili-video-notes/scripts/transcribe_local.py \
  work/BV13rWn6uEzZ/audio/BV13rWn6uEzZ.wav \
  --out work/BV13rWn6uEzZ/txt/BV13rWn6uEzZ_whisper
```

`transcribe_qwen.mjs` auto-discovers a transcribe.cpp GGUF and prefers **1.7B Q8_0** (accuracy) over 0.6B (speed). Reference: a 7–8 minute episode takes tens of seconds on a modern desktop. It writes `<out>.txt` and `<out>_chunks.jsonl` (no `_simp`). Use `--backend cpu` to force CPU; default `auto` uses Vulkan/Metal when available. If you want the 1.7B model, download it once with `python scripts/download_qwen_model.py`.

For a multi-part video, pass the page URL (`...?p=2`) to `prepare_audio.py`, or `--page 2` to `bili_meta.py`.

## Pipeline Rules

1. **Subtitles first.** `bili_meta.py` prints `SUBTITLES n` or `SUBTITLES none`. Prefer an official/AI subtitle file when available; still normalize it and check coverage against the duration.
2. **Download audio only when needed.** Use yt-dlp; for login-only videos pass `--cookies <netscape-cookie-file>`. Bilibili rate limits can return 412/-799; slow down rather than retrying aggressively.
3. **Force 16 kHz mono WAV.** `prepare_audio.py` does this. `transcribe_local.py` rejects other WAV formats.
4. **Chunking is mandatory for both backends.** The Whisper runtime handles one 30-second window per request and silently truncates longer input. Qwen can accept longer audio, but full-length decoding degrades on long Chinese lectures (missing/incorrect terms), so use the same 29 s window / 27 s hop for quality and speed. Both scripts write chunk logs and stitch boundary overlaps.
5. **Use the correct local runtime.** Whisper requires `AudioItem.from_uri(path)` (inline bytes are rejected) and a model registered with task `automatic-speech-recognition`. Qwen requires the SpeakMore GGUF and `transcribe-cpp` runtime; the Node script loads `TranscribeModel` and reuses one session for all chunks.
6. **Write UTF-8 files.** Windows console may show mojibake; never judge transcript quality from stdout. Read `*_simp.txt` and `*_chunks.jsonl`.

## Summarization Rules

Use `references/note_template.md` for the output structure. Read the full simplified transcript before writing.

- Separate **source claims** from **your inference**. Mark conclusions not directly stated as “推断”.
- Preserve formulas, parameters, thresholds, and data windows. Do not round away meaningful values.
- Label numeric results as “公开测算/示例” when the speaker cites them; do not present them as independently verified.
- When ASR is ambiguous, write “转写不清” and give the most likely term. Never invent a number or name to fill a gap.
- Correct common finance homophones using `references/pipeline_details.md`; keep the raw transcript untouched for audit.
- Prefer paraphrase. Do not reproduce long verbatim passages; short quoted phrases are fine.
- End with an actionable checklist only when the content supports one. Do not force project-specific actions.

Quality gate before summarizing:

- `chars` (Qwen) or `chars_simp` (Whisper) divided by `duration_s` is roughly 3–5 Chinese characters per second for continuous speech. Far below that means truncation or model failure.
- The last chunk's `end` in `*_chunks.jsonl` must equal the audio duration.
- Scan for repeated phrase loops (e.g. the same clause 10+ times). Use `--clean-repeats` or remove the loop manually and note it.
- If only the first ~30 seconds were transcribed, chunking was bypassed. Rerun with this skill's script.

## Troubleshooting

| Symptom | Fix |
|---|---|
| Qwen3-ASR GGUF not found | Run `python scripts/download_qwen_model.py`, or pass `--model` / set `QWEN_ASR_GGUF` |
| 1.7B is present but 0.6B is used | Auto prefers 1.7B Q8_0; pass `--model` explicitly and check the filename contains `1.7B` |
| `transcribe-cpp runtime not found` | Pass `--runtime` to SpeakMore's `app/node_modules/transcribe-cpp/dist/index.js`, or set `TRANSCRIBE_CPP_RUNTIME` |
| Qwen full-audio output is degraded | Never decode a whole lecture in one call; use `transcribe_qwen.mjs` with 29/27 chunks |
| Qwen runs slowly | Default `auto` uses Vulkan/Metal; try `--backend cpu` only as fallback. Check GPU drivers |
| LM Studio loads `qwen3-asr` but has no audio API | LM Studio REST only accepts text/image; use `transcribe_qwen.mjs` with a transcribe.cpp single-file GGUF, not the LM Studio two-file package |
| `Node.js < 22` | Upgrade Node; the Qwen script and `transcribe-cpp` require Node 22+ |
| `foundry-local-sdk not installed` | `pip install foundry-local-sdk` in the ASR venv |
| `no local Whisper model found` | Pass `--model-dir` to the directory containing `genai_config.json` |
| `Inline audio data ... not supported` | Use `AudioItem.from_uri`; use the bundled Whisper script |
| Whisper output stops at ~30 s | Chunking was bypassed; use `transcribe_local.py` |
| `model_id is already registered` | The script reuses or re-registers; delete the ASR work dir if the path changed |
| Bilibili 412 / -799 / login modal | Slow down, pass cookies, or use a public mirror; do not hammer |
| `SUBTITLES none` but page shows captions | AI subtitles often require login; retry with `--cookie` |
| Console shows garbled Chinese | Read the UTF-8 files, not stdout |
| Transcript is too short | Check duration, last chunk end, language (`--language zh`), and whether subtitles were mistakenly used |

## Output Convention

```
work/<BVID>/
├── <BVID>.meta.json
├── subtitles/<BVID>.<lan>.txt|.srt      # if available
├── audio/<BVID>.wav
└── txt/<BVID>.txt                       # Qwen preferred; Whisper also writes _simp.txt
    txt/<BVID>_chunks.jsonl
    txt/<BVID>_whisper.txt               # optional fallback output
    summary.md
```

If the project has a knowledge base (for example `knowledge/`), copy the final summary there with a dated filename. Keep raw transcripts in the work directory unless the user asks to archive them.

## Resources

- `scripts/bili_meta.py` — metadata and subtitle discovery/download.
- `scripts/prepare_audio.py` — yt-dlp audio download and WAV conversion.
- `scripts/transcribe_qwen.mjs` — preferred Qwen3-ASR chunked transcription (1.7B/0.6B auto).
- `scripts/download_qwen_model.py` — download the official transcribe.cpp 1.7B Q8_0 GGUF.
- `scripts/transcribe_local.py` — fallback Foundry Local Whisper chunked transcription and stitching.
- `references/pipeline_details.md` — runtime/API details, Qwen vs Whisper results, homophone table, quality checks.
- `references/note_template.md` — structured note template.