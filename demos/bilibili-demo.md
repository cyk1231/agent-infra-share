# B 站视频转文字 Demo

## 场景

把一个公开 B 站视频（或系列中的一集）转成可核对的文字稿，再整理成结构化中文笔记。字幕优先；没有字幕时下载音频，用本地 ASR 分块转录（29s 窗 / 27s 跳）。

## 准备

```bash
python -m venv asr-env
source asr-env/bin/activate        # Windows: asr-env\Scripts\activate
pip install -r skills/bilibili-video-notes/requirements.txt
```

ASR 后端二选一：

- Qwen3-ASR（推荐）：SpeakMore 的 0.6B GGUF + `transcribe-cpp`（Node.js 22+）；或 `python skills/bilibili-video-notes/scripts/download_qwen_model.py` 下载 1.7B Q8_0。
- Foundry Local Whisper-small：`pip install foundry-local-sdk` 并准备本地模型目录。

## 跑通一集

```bash
python skills/bilibili-video-notes/scripts/bili_meta.py <BVID> --out work/<BVID> --download-subs
# 输出 SUBTITLES none 时：
python skills/bilibili-video-notes/scripts/prepare_audio.py <BVID> --out work/<BVID>/audio
node skills/bilibili-video-notes/scripts/transcribe_qwen.mjs work/<BVID>/audio/<BVID>.wav --out work/<BVID>/txt/<BVID>
```

产出：

```
work/<BVID>/
├── <BVID>.meta.json
├── subtitles/<BVID>.<lan>.txt|.srt   # 有字幕时
├── audio/<BVID>.wav                  # 16 kHz mono
└── txt/<BVID>.txt + _chunks.jsonl
    summary.md
```

## 登录可见视频

需要自备 Netscape Cookie 文件，例如：`--cookies cookies.txt`（`prepare_audio.py`）或 `--cookie "SESSDATA=…"`（`bili_meta.py`）。仓库不包含任何 Cookie；不要把 Cookie 写入日志或提交到仓库。

## 验收

- 有字幕：字幕覆盖时长与视频一致，跳过 ASR。
- 无字幕：`_chunks.jsonl` 最后一块结束时间接近音频时长；无整段截断。
- 笔记含来源、时间戳与不确定标记；仅用于已获授权的内容。
