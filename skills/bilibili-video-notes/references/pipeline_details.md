# Pipeline Details

## Bilibili Metadata

- View: `GET https://api.bilibili.com/x/web-interface/view?bvid=<BVID>`.
  Returns `title`, `desc`, `duration`, `owner`, `pages[]` (each with `cid`, `part`, `duration`).
- Player: `GET https://api.bilibili.com/x/player/v2?bvid=<BVID>&cid=<CID>`.
  `data.subtitle.subtitles[]` contains `lan`, `lan_doc`, `subtitle_url`.
- Subtitle JSON: `body[]` with `from`, `to`, `content`; convert to SRT/TXT.
- `code` non-zero means an API-level failure. 412/-799 usually means rate limiting or login required; slow down or supply cookies.
- For multi-part videos, the `cid` of the requested page is required. Do not use the first page's `cid` for `?p=2`.

## Local Whisper Runtime

- Model layout (OpenLess): `%APPDATA%\OpenLess\models\foundry-local\Microsoft\openai-whisper-small-generic-cpu-4\v4`
  containing `genai_config.json`, `inference_model.json`, ONNX encoder/decoder, tokenizer files.
  If your weights live elsewhere, pass `--model-dir`.
- Python SDK v2: `foundry-local-sdk`. Use `Configuration(app_name=..., app_data_dir=..., model_cache_dir=..., logs_dir=...)`, then `FoundryLocalManager(config)`, `manager.get_catalog(CatalogType.LOCAL)`.
- Register a local model with `ModelInfoBuilder().set_string_property("task", "automatic-speech-recognition")`; model IDs must be `<name>:<version>`.
- `AudioSession(model)` requires the model task to be `automatic-speech-recognition`.
- `AudioItem.from_uri(absolute_wav_path, "wav")` is required. Inline bytes are rejected with `Inline audio data without streaming (ItemQueue) is not yet supported`.
- Language hint: `RequestOptions(additional_options={"language": "zh"})`. Empty string means no hint.
- The runtime processes one 30-second window per request. Longer files are silently truncated to the first window; always chunk.
- `SpeechResultItem.text` is the aggregate transcript; `TextItem` may also be present. Prefer the aggregate.

## Qwen3-ASR 0.6B (Preferred When Available)

- Model: `<SpeakMore install dir>\models\qwen3-asr-0.6b-q8\Qwen3-ASR-0.6B-Q8_0.gguf` (SpeakMore's Q8_0 GGUF, ~812 MB).
- Runtime: `<SpeakMore install dir>\versions\<version>\app\node_modules\transcribe-cpp\dist\index.js`; SpeakMore's Electron app bundles it. System Node 22+ can import it.
- API: `TranscribeModel.load(gguf, { backend: "auto" | "cpu" | "vulkan" })` → `createSession()` → `session.run(float32Pcm, { timestamps: "none" })` → `{ text, language }`.
- Input: 16 kHz mono float32 PCM. `transcribe_qwen.mjs` parses PCM16 WAV directly; no ffmpeg step needed after `prepare_audio.py`.
- **Always chunk.** Full-length decoding of a 7.6-minute Chinese lecture degraded terms and dropped/merged phrases. With 29 s / 27 s chunks, the same audio produced 2,392 characters in ~10.5 s and was clearly better than Whisper-small (2,275 chars, ~36 s) on terms such as 因子/因变量/自变量/正交化/截距/Barra/双重排序.
- CPU fallback: 30 s chunk ~4.3 s on this machine; Vulkan `auto` ~0.6 s per 30 s chunk after warm-up.
- Qwen output is simplified Chinese with punctuation; no OpenCC step. The chunked script writes only `.txt` and `_chunks.jsonl`.
- Remaining Qwen errors to correct in summaries: `RAT二十`/`Direct二十` → Ret20/D_Ret20; `Steff Models` → statsmodels; `at constant` → `add_constant`; `Barr` → Barra; `正交换` → 正交化; `旧旧` → 旧酒.

## Qwen3-ASR 1.7B (Accuracy Option)

- Official transcribe.cpp repo: `handy-computer/Qwen3-ASR-1.7B-gguf` (Apache-2.0, `library_name: transcribe.cpp`).
- Q8_0 file: `Qwen3-ASR-1.7B-Q8_0.gguf`, **2,185,030,624 bytes (~2.04 GiB)**. Q8_0 FLEURS metrics from the repo card: zh CER 7.14, en WER 3.23, yue CER 6.13.
- Download once: `python scripts/download_qwen_model.py`. Default path:
  `%USERPROFILE%\.cache\bilibili-video-notes\qwen3-asr-1.7b\Qwen3-ASR-1.7B-Q8_0.gguf` (falls back to `~/.cache/bilibili-video-notes` when `D:` is absent).
- `transcribe_qwen.mjs` auto-discover roots: SpeakMore `models/`, `%USERPROFILE%\.cache\bilibili-video-notes`, the user cache, `./models`, `./.models`; it prefers `1.7B` over `0.6B`, and Q8_0 over lower quants. Override with `--model`.
- 1.7B is the accuracy option; 0.6B is the fast option. On a 16 GB GPU either fits; 1.7B uses more VRAM and is slower per 30 s chunk. Keep chunking at 29/27 for both.
- Measured on this project (RTX 5060 Ti 16GB, 10-1, 458 s): **1.7B Q8_0 17.0 s / 2,395 chars**, **0.6B 10.5 s / 2,392 chars**, Whisper-small 36 s / 2,275 chars. 1.7B fixed `statsmodels / Barra / VOL20 / 正交化 / 因变量`; residual errors include `这一批奖` (因子), `Rat二十/Direct二十` (Ret20/D_Ret20), `STR DUL二十` (STR_VOL20).
- The 1.7B model is a single transcribe.cpp GGUF. Do not point `--model` at LM Studio's two-file `Q8_0 + mmproj` package.
- Optional SpeakMore dictation integration: add a `qwen3-asr-1.7b-q8` entry to `src/models/catalog.mjs` with the same `origin.revision` and file sha256, copy the GGUF to `models/qwen3-asr-1.7b-q8/`, and write a matching `.complete.json` receipt. Then `speakmore transcriber` lists it as downloaded; switch with `speakmore transcriber qwen3-asr-1.7b-q8`. Keep the catalog backup; app updates can overwrite it.

## LM Studio Is Not an ASR API

LM Studio 0.4.x can load `ggml-org/Qwen3-ASR-1.7B-GGUF` and shows it as `qwen3-asr-1.7b` (architecture `qwen3vl`), but it does not expose a batch/audio transcription endpoint:

- `POST /api/v1/chat` accepts only `text` and `image` inputs. An audio content block is rejected with: `content objects must have a 'type' field that is either 'text' or 'image_url'`.
- `POST /v1/audio/transcriptions` is not an LM Studio route (`Unexpected endpoint or method`).
- The bundled `asrworker` is used by the app's internal dictation/Bionic flow, not by the public REST API.
- The LM Studio model is a two-file llama.cpp package (`Qwen3-ASR-1.7B-Q8_0.gguf` + `mmproj-...gguf`); `transcribe.cpp`'s Qwen3-ASR adapter expects a single `gguf`.

Do not use LM Studio as the backend for batch video transcription. Use `transcribe_qwen.mjs` with a transcribe.cpp single-file GGUF, or run `Qwen/Qwen3-ASR-1.7B-hf` through `qwen-asr` with CUDA. Keep Qwen3-ASR 0.6B as the fast default; 1.7B is the accuracy option on a 16 GB GPU.

## Chunking and Stitching

- Window 29 s, hop 27 s: 2 s overlap captures words cut at boundaries.
- Read WAV with Python `wave` (Whisper) or a small PCM16 parser (Qwen); require mono, 16-bit, 16 kHz.
- Whisper: stitch normalized suffix/prefix overlaps of 4–40 characters; OpenCC t2s makes traditional/simplified boundary text comparable.
- Qwen: stitch with a longest-common-substring aligner over the last 80 and first 80 clean characters. Qwen sometimes emits extra characters after the true overlap; the aligner drops the duplicated prefix and boundary punctuation. If no overlap is found, strip trailing punctuation from the accumulated text and leading punctuation from the new text before joining.
- Check the last chunk's `end` against the audio duration.
- Repetition loops are a known Whisper failure. The script offers `--clean-repeats`, which collapses an exact 4–30 character phrase repeated 3+ times. Review the result; do not blindly collapse legitimate repetition.

## Homophone / Terminology Correction

Use these when summarizing; keep the raw transcript untouched.

| ASR output | Likely term |
|---|---|
| 银子 / 音子 / 鹰子 | 因子 |
| 结局 | 截距 |
| 阅读 IC / 阅读相关 | Rank IC / 秩相关 |
| 蚕叉 / 惨差 | 残差 |
| 节面 / 界面 | 截面 |
| 等全相加 | 等权相加 |
| 中信化 / 适值中性化 | 中性化 / 市值中性化 |
| 字辨量 / 自便量 | 自变量 |
| 音辨量 | 因变量 |
| 回彻 | 回撤 |
| 下谱 | 夏普 |
| 互生 300 | 沪深 300 |
| 中正 500 | 中证 500 |
| 正交化 / 中性化 | 同一个动作的不同叫法（按语境） |
| 纯净鹰子 | 纯净因子 |
| 末路英雄 / 内力绵长 | 视频原话，保留 |
| 驱逸 / 驱使因子 | 趋势因子 |
| D-Rate20 / D-RAT20 / Direct二十 | D_Ret20 |
| RAT二十 / right 二十 | Ret20 |
| Steff Models | statsmodels |
| at constant | add_constant |
| Barr | Barra |
| 正交换 / 重量化 | 正交化 |
| 因子量 | 因变量 |
| 特征二式 / Turner 二十 | Turn20 |
| 旧旧 | 旧酒 |
| 阅读反转 | 反转更强（按语境，未必是 Rank） |
| CPV | CPV（价量相关合成因子） |

If a number sounds implausible, mark it “转写不清” rather than guessing. Cross-check with the on-screen table when available.

## Quality Checklist

- `chars` (Qwen) or `chars_simp` (Whisper) vs `duration_s`: continuous Chinese speech is roughly 3–5 chars/sec. A 7-minute video should produce thousands of characters, not a few hundred.
- Last chunk end equals duration; chunk count is roughly `ceil((duration - window) / hop) + 1`.
- First and last sentences are present; no “only the intro” pattern.
- Repeated-clause loops removed or flagged.
- Named entities, numbers, formulas reviewed against context; uncertain items marked.
- Raw and simplified transcripts preserved; summary links to them.

## Bilibili / yt-dlp Notes

- yt-dlp format: `bestaudio[ext=m4a]/bestaudio/best`; `noplaylist=True`.
- For login-only content, pass a Netscape cookie file (`--cookies`). Do not paste cookies into logs.
- Bilibili may throttle anonymous requests; use one request at a time and avoid tight retry loops.
- Subtitles are often absent for small creators; absence is normal. Fall back to ASR.
- Audio and transcripts stay local. Do not upload copyrighted audio to third-party services without permission.

## Output Contract

Each script prints short ASCII status lines. `transcribe_local.py` ends with a single JSON line:

```json
{"audio":"...","duration_s":458.2,"chunks":17,"chars_raw":2247,"chars_simp":2247,"raw":"...","simp":"...","chunks_log":"..."}
```

`transcribe_qwen.mjs` ends with:

```json
{"engine":"qwen3-asr-0.6b-q8","audio":"...","duration_s":458.22,"chunks":17,"chars":2392,"load_ms":967,"transcribe_ms":10520,"backend":"auto","text":"...","chunks_log":"..."}
```

Use the JSON to decide whether the transcript is complete before summarizing.