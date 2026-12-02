# 复现指南与验收标准

## 环境基线

- Windows 11 / Git Bash；Python 3.12；Node.js 22+（仅 B 站 Qwen 后端需要）。
- GPU 参考：RTX 5060 Ti 16 GB；LM Studio 运行 `qwen3-vl-8b-instruct`（Q6_K + mmproj F16）。
- 无需 GPU 的路径：GLM 云端引擎（可选）；记忆协议完全不需模型。

## 1. handwriting-digitizer

### 复现步骤

1. `python skills/handwriting-digitizer/scripts/init_workspace.py <ws>`，进入 `<ws>` 安装依赖。
2. 启动 LM Studio，加载视觉模型，图片上限设为 4096（详见 `usage-and-permissions.md`）。
3. 把 1–2 页手写 PDF 放进 `inbox/`：
   ```bash
   python -m pipeline.ingest inbox/a.pdf
   python -m pipeline.batch --start 1 --limit 2 --no-glm   # 先只跑本地
   python -m pipeline.batch                              # 有 GLM key 时做第二引擎与对账
   ```
4. 打开 `work/drafts/<页>.md` 对照 `work/pages/<页>.png`，修正 `【待确认】` 行并删除标记。
5. `python -m pipeline.review work/drafts/<页>.md`；检查 `profile/handwriting_rules.md`、`profile/postprocess.json` 是否更新。
6. `python -m pipeline.calib_sheet` → 填写 → `python -m pipeline.calib_eval`。

### 验收标准（与 Demo 同口径）

- 85 页批处理：本地转录 85、GLM 对账 85、draft 85、图区 47 页。
- 第 1 页初稿 vs 人工校对：CER 3.68%；样品编号规则启用前 0/7、启用后 7/7。
- 校准表 46 项（两次书写取较好）：原始全对 28 / 失败 10；加后处理 33 / 6；自由连笔段落 CER 1.9%。
- 用户自己的笔记不要求复刻这些数字；验收点是**流程可跑通 + 校准表可重复评分**。

### 演示视频

`demos/handwriting-digitizer-demo.mp4`（3:30，章节见 README）。视频由真实终端录制（asciinema）+ 真实产物渲染而成；`m02`/`m04` 为真实命令回放，`m03`/`m05` 使用项目真实稿件与校准结果。

## 2. personal-memory-protocol

### 复现步骤

```bash
cp -r demos/memory-sample-vault ~/memory-demo
cd ~/memory-demo
```

对 Agent 说「整理一下」，或使用 `assets/portable-prompt.md`。预期：

| 原文件 | type | 新路径 | 话题 |
|---|---|---|---|
| 周三组会.md | 事件 | `10-日志/YYYY-MM/` | 例会/流程 |
| rsync备份.md | 知识 | `30-知识/` | 工具/备份 |
| 工具应该适应人.md | 观点 | `20-想法/` | 工具观 |

同时 `00-索引` 的 MOC/首页/统计/话题表更新，frontmatter 补齐 `title/aliases/type/created/updated/tags`。

### 验收标准

- 三篇文件被移动到对应目录，原文件不删除（移动）。
- 每篇有合法 `type` 与 1–3 个 `话题/…` 标签。
- 汇报表格包含原文件、type、新路径、话题与回滚说明。
- `00-收件箱` 清空；无法判断的文件留在收件箱并标注待确认。

## 3. bilibili-video-notes

### 复现步骤

```bash
python -m venv asr-env && source asr-env/bin/activate    # Windows: asr-env\Scripts\activate
pip install -r skills/bilibili-video-notes/requirements.txt

python skills/bilibili-video-notes/scripts/bili_meta.py <BVID> --out work/<BVID> --download-subs
# SUBTITLES none 时：
python skills/bilibili-video-notes/scripts/prepare_audio.py <BVID> --out work/<BVID>/audio
node skills/bilibili-video-notes/scripts/transcribe_qwen.mjs work/<BVID>/audio/<BVID>.wav --out work/<BVID>/txt/<BVID>
```

### 验收标准

- 有字幕：保存 `.txt/.srt`，覆盖时长与视频一致，跳过 ASR。
- 无字幕：生成 16 kHz 单声道 WAV；`txt/<BVID>.txt` 与 `_chunks.jsonl` 存在，最后一块结束时间接近音频时长（无截断）。
- 笔记：按 `references/note_template.md` 生成 `summary.md`，含来源链接、时间戳与不确定标记。
- 登录视频：仅在提供 Cookie 文件时成功；仓库中无 Cookie。

## 通用验收清单

- [ ] 三个 Skill 均出现在 `/skills` 列表并可触发
- [ ] 按 `usage-and-permissions.md` 配好依赖，无密钥泄露
- [ ] 每个 Demo 至少跑通「一条最小路径」
- [ ] 产物目录、文件名与文档描述一致
- [ ] 隐私扫描报告中列出的脱敏项均落实
