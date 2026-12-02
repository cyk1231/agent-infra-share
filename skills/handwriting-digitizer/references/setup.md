# Setup

## Python

Requires Python ≥3.10 (tested 3.12) and `uv`.

```bash
cd <workspace>
uv venv .venv
uv pip install -p .venv/Scripts/python.exe -r requirements.txt   # Windows
# uv pip install -r requirements.txt                              # macOS/Linux
```

Dependencies: `pymupdf`, `pillow`, `rapidfuzz`.

## Local vision engine (LM Studio, recommended)

Tested model: **Qwen3-VL-8B-Instruct** (GGUF Q6_K + mmproj F16), ~7.9 GB, fits a 16 GB GPU.

1. Download GGUF from Hugging Face or a mirror:
   - repo `lmstudio-community/Qwen3-VL-8B-Instruct-GGUF`
   - files `Qwen3-VL-8B-Instruct-Q6_K.gguf` (~6.7 GB) and `mmproj-Qwen3-VL-8B-Instruct-F16.gguf` (~1.2 GB)
   - `lms get` may not index this repo; downloading the two files and copying them into `<LM Studio models dir>/lmstudio-community/Qwen3-VL-8B-Instruct-GGUF/` works.
2. Restart the LM Studio server so it rescans models, then:
   ```bash
   lms server start
   lms load qwen3-vl-8b-instruct --gpu max -c 32768 -y
   lms ps
   ```
3. **Raise the image resolution cap** in `settings.json` (LM Studio user data):
   `chat.imageInputs.userMaxImageDimensionPixels` → `4096`. The default 2048 silently downscales 300-DPI pages and measurably hurts digit accuracy.
4. Endpoint: `http://localhost:1234/v1` (override with `--base` or `LMSTUDIO_BASE`).

## Cloud engine (GLM, optional but recommended as second opinion)

- Get an API key at bigmodel.cn (or z.ai) and write `GLM_API_KEY` into `.env`.
- `glm-4.6v` chat vision is used by `pipeline.glm_chat` for the second transcript.
- `pipeline.glm_ocr` calls the `layout_parsing` endpoint (`glm-ocr`, 0.9B) which returns Markdown + layout boxes (figure regions). It is pay-as-you-go; a "1113 余额不足" error means the account needs a small balance top-up (套餐额度 does not cover it).
- Costs are small: thousands of pages are typically a few CNY; the batch runner degrades to local-only after repeated GLM failures.

## Optional alternatives

- GLM-OCR local via vLLM/SGLang (Linux/WSL2) or Ollama; fine-tune later with LLaMA-Factory (official tutorial in `zai-org/GLM-OCR`).
- Any OpenAI-compatible vision endpoint can replace LM Studio through `pipeline.recognize --base`.

## Environment variables

| Variable | Purpose |
|---|---|
| `GLM_API_KEY` | GLM chat + layout parsing |
| `GLM_BASE_URL` | default `https://open.bigmodel.cn/api/paas/v4` |
| `LMSTUDIO_BASE` | default `http://localhost:1234/v1` |