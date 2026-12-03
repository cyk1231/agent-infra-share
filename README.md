# Agent 基建共创小组分享 · 三件套

三个可复现、可实操的 Agent 基建 Skill：**自进化手写电子化**、**个人记忆整理协议**、**B 站视频转文字**，外加一个**远程开机与网络保活**底座。仓库包含源码、Demo 视频、示例数据、复现步骤与配置/权限说明。

> 分享链接：https://github.com/cyk1231/agent-infra-share
> 一页版分享说明：`docs/share-handout.md`（适合发群/现场对照）

## 一条主线

手写内容和视频内容不是两件事：它们先各自变成「可核对的一手 Markdown」，再统一进入个人记忆库归档。

```
手写 PDF ──> handwriting-digitizer ──┐
                                     ├──> 带来源锚点的 Markdown ──> personal-memory-protocol ──> 结构化知识库
B 站视频 ──> bilibili-video-notes ───┘                                   ↑
                          └────────── 校对 / 校准反馈 ───────────────────┘
```

一键串联入口：`integrations/kb-intake/intake.py`（手写 PDF 与视频转写 → 知识库收件箱）。架构、数据契约与边界见 [`docs/one-pipeline.md`](docs/one-pipeline.md)。

## Demo 视频

[`demos/handwriting-digitizer-demo.mp4`](demos/handwriting-digitizer-demo.mp4) — 1920×1080，3 分 30 秒，中文旁白。

| 时间 | 内容 |
|---|---|
| 0:00–0:19 | 两份手写 85 页 → 可校对 Markdown |
| 0:19–0:57 | 六段流水线：渲染 → 双引擎 → 对账 → 校对 → 画像 → 校准 |
| 0:57–1:20 | 真实终端：本地 Qwen3-VL 识别一页 |
| 1:20–1:47 | 双引擎对账：原件 vs 带【待确认】标记的稿件 |
| 1:47–2:19 | 真实终端：`review` 回流、快照与画像重建 |
| 2:19–2:56 | 校准表：46 项、分类错误分布、可回归 |
| 2:56–3:30 | 规模数字与技能交付 |

## 三件套一览

| Skill | 解决什么问题 | 可实操入口 | 依赖 / 权限 |
|---|---|---|---|
| `handwriting-digitizer` | 扫描/平板手写 PDF → 双档 Markdown；校对的错误沉淀为画像与规则，逐页变准 | 用你自己的手写 PDF 跑 `ingest → batch → review`；校准表可当回归测试 | Python + LM Studio 视觉模型；GLM key 可选；本机文件读写 |
| `personal-memory-protocol` | 把散落的 Markdown 笔记整理成可交接的个人记忆库（四类：事件/观点/知识/记录） | 用 `demos/memory-sample-vault` 直接试跑 | 任意能读写文件的 Agent；无网络；Obsidian 可选 |
| `bilibili-video-notes` | B 站视频 → 字幕优先 / 本地 ASR 转录 → 结构化中文笔记 | 给一个公开 BVID 即可跑通 | Python 3.12 + yt-dlp + 本地 ASR 模型；登录视频才需 Cookie |

## 快速开始

### 0. 安装 Skill

把 `skills/` 下的目录复制到用户技能目录（Qoder Desktop：`%USERPROFILE%\.qoder-cn\skills\`），或使用 `dist/` 下的 zip 包安装；重启会话或 `/skills reload` 后可用 `/handwriting-digitizer`、`/personal-memory-protocol`、`/bilibili-video-notes` 调用。

### 1. 自进化手写电子化（约 15 分钟跑通一页）

```bash
python skills/handwriting-digitizer/scripts/init_workspace.py ~/notes-ws
cd ~/notes-ws
uv venv .venv && uv pip install -p .venv/Scripts/python.exe -r requirements.txt

# 启动 LM Studio，加载 qwen3-vl-8b-instruct，并把图片上限设为 4096（见 docs/usage-and-permissions.md）
python -m pipeline.ingest inbox/your-notes.pdf
python -m pipeline.batch            # 本地识别 +（可选）GLM 对账 + 图区 + 校对稿
python -m pipeline.assemble "<source stem>"
```

- 校对 `work/drafts/<页>.md` 里带 `【待确认：本地 X / GLM Y】` 的行，删掉标记后运行 `python -m pipeline.review <draft>`，画像与规则会自动更新。
- 校准：`python -m pipeline.calib_sheet` 生成表 → 打印/平板填写 → `python -m pipeline.calib_eval` 评分。同一张表可反复做回归。
- 详细步骤与验收数字：`demos/handwriting-demo.md`、`docs/reproducibility.md`。

### 2. 个人记忆整理协议（5 分钟体验）

```bash
cp -r demos/memory-sample-vault ~/memory-demo
cd ~/memory-demo
```

对 Agent 说「整理一下」，或把 `skills/personal-memory-protocol/assets/portable-prompt.md` 交给任意支持文件读写的大模型。预期：`00-收件箱` 的三篇假笔记被分到事件/观点/知识目录，并补齐 frontmatter、话题与索引；详细预期见 `demos/memory-demo.md`。

### 3. 一键串联（手写 + 视频 → 知识库）

```bash
python integrations/kb-intake/intake.py \
  --vault ~/my-vault \
  --hd-workspace ~/notes-ws \
  --pdf ~/inbox/实验记录.pdf --pages 1-3 \
  --bvid BV1xxxxxxxxx
```

写入知识库 `00-收件箱/` 后，对 Agent 说「整理一下」即可完成判类、话题与索引。

### 4. 基建底座：远程开机与网络保活

人在外面，经 Tailscale 到达常开中继（路由器/小盒子），中继在本地 LAN 发 WoL 魔术包唤醒台式机；中继同时负责网络掉线后的重新认证与保活。

- 公开路线：官方 OpenWrt + Tailscale + Dropbear + `etherwake` + `wake-pc.sh`
- 替代路线：树莓派/迷你主机/旧手机做独立中继，逻辑相同
- 目录：[`integrations/remote-boot/`](integrations/remote-boot/README.md)；刷机 runbook 与通用保活指南在 `docs/` 下
- 不在仓库中的内容：厂商调试入口、学校专用认证二进制、真实 MAC/IP/Tailscale 地址、固件二进制、任何账号密码

### 5. B 站视频转文字（以公开视频为例）

```bash
python -m venv asr-env && . asr-env/bin/activate   # Windows: asr-env\Scripts\activate
pip install -r skills/bilibili-video-notes/requirements.txt

python skills/bilibili-video-notes/scripts/bili_meta.py <BVID> --out work/<BVID> --download-subs
python skills/bilibili-video-notes/scripts/prepare_audio.py <BVID> --out work/<BVID>/audio
node skills/bilibili-video-notes/scripts/transcribe_qwen.mjs work/<BVID>/audio/<BVID>.wav --out work/<BVID>/txt/<BVID>
```

字幕优先；无字幕才下载音频走本地 ASR。登录可见视频需自备 Netscape Cookie 文件，仓库不包含任何 Cookie 或账号数据。详见 `demos/bilibili-demo.md`。

## 可复现性（验收数字）

- 手写 Demo：85 页（55 扫描 + 30 平板矢量）、47 页图区、89 处待确认标记
- 第 1 页初稿 vs 人工校对：CER 3.68%；样品编号后处理前后 0/7 → 7/7
- 校准表：46 项；原始全对 28 / 失败 10，加后处理 33 / 6；自由连笔段落 CER 1.9%
- 完整复现路径：`docs/reproducibility.md`

## 权限与配置

- 手写：需要本机文件读写；LM Studio 服务（默认 `localhost:1234`）；GLM key 只存本地 `.env`，仓库不包含密钥。模型与显存建议见 `docs/usage-and-permissions.md`。
- 记忆：只读写目标 Markdown 文件夹；协议只移动、不删除；不需要联网。
- B 站：需要访问 B 站；本地 ASR 模型需自备（Qwen3-ASR GGUF 或 Foundry Local Whisper）；Cookie 仅在你为登录视频显式传入时使用。

## 隐私与合规

Demo 视频与技能均已做过隐私扫描：第三方姓名、实验室房号、个人缩写、机器路径与账号信息已移除或打码；仓库不包含 API key、Cookie、Token、`.env`。Demo 视频保留作者本人的手写与实验记录片段，已获作者同意用于本次分享。详见 `docs/privacy-scan.md`。

## 目录结构

```
skills/               三个 Skill 源码
demos/                Demo 视频、示例记忆库、演示步骤
docs/                 一条主线、复现、配置/权限、隐私扫描报告
integrations/         kb-intake（一键入库）与 remote-boot（远程开机/保活）
dist/                 三个 Skill 的 zip 安装包
```

## License

MIT（见 `LICENSE`）。各 Skill 参考的第三方模型/工具遵循其各自许可证。
