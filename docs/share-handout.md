# 分享说明 · Agent 基建三件套（一页版）

> 面向 Agent 基建共创小组。目标：三件都能看懂、至少一件能当场跑。
> 仓库：https://github.com/cyk1231/agent-infra-share

## 一条主线

手写 PDF 和 B 站视频先各自变成「可核对的一手 Markdown」，再统一交给个人记忆协议归档，形成结构化知识库；手写校对与校准再反哺识别。

```bash
# 一键：手写 PDF + 视频 → 知识库收件箱
python integrations/kb-intake/intake.py --vault ~/my-vault \
  --hd-workspace ~/notes-ws --pdf ~/inbox/实验记录.pdf --pages 1-3 --bvid BV1xxxxxxxxx
```

架构与数据契约：`docs/one-pipeline.md`。

## 基建底座：远程开机与网络保活

常开中继（路由器/小盒子）+ Tailscale + WoL：人在外面唤醒台式机，继续跑上面的流水线；中继负责网络重连与保活。公开路线只用官方 OpenWrt 与通用脚本，学校专用认证二进制与真实网络参数不入库：`integrations/remote-boot/`。

## 三件套

| # | Skill | 一句话 | 现场能做什么 |
|---|---|---|---|
| 1 | `handwriting-digitizer` | 扫描/平板手写 PDF → 可校对 Markdown；校对沉淀为画像与规则，逐页变准 | 用自己的 1 页手写跑通识别与对账；填一张校准表得到真实准确率 |
| 2 | `personal-memory-protocol` | 散落的 Markdown 笔记 → 可交接的个人记忆库（事件/观点/知识/记录） | 复制示例库，让任意 Agent「整理一下」 |
| 3 | `bilibili-video-notes` | B 站视频 → 字幕优先/本地 ASR → 结构化中文笔记 | 给一个公开 BVID 跑通转写链路 |

## Demo

- 视频：[handwriting-digitizer-demo.mp4](https://github.com/cyk1231/agent-infra-share/blob/main/demos/handwriting-digitizer-demo.mp4) — 3:30，1080p
- 章节：片头 → 六段流水线 → 本地识别（真实终端）→ 双引擎对账 → 校对回流（真实终端）→ 校准闭环 → 规模与交付
- 手写 Demo 的关键数字：85 页、47 页图区、89 处待确认；p1 初稿 CER 3.68%；样品编号 0/7→7/7；校准 46 项 28→33 全对、失败 10→6；自由连笔 CER 1.9%

## 现场 15 分钟路径（推荐）

```bash
# 1) 手写：建工作区 + 跑一页
python skills/handwriting-digitizer/scripts/init_workspace.py ~/notes-ws
cd ~/notes-ws
uv venv .venv && uv pip install -p .venv/Scripts/python.exe -r requirements.txt
python -m pipeline.ingest inbox/一页手写.pdf
python -m pipeline.batch --start 1 --limit 1 --no-glm

# 2) 记忆：复制示例库，对 Agent 说「整理一下」
cp -r ../agent-infra-share/demos/memory-sample-vault ~/memory-demo

# 3) B 站：公开视频一条命令起步
python skills/bilibili-video-notes/scripts/bili_meta.py <BVID> --out work/<BVID> --download-subs
```

手写前置：LM Studio 加载 `qwen3-vl-8b-instruct`，图片上限设为 4096（详见 `docs/usage-and-permissions.md`）。GLM key 可选；不配则只用本地引擎。

## 体验入口与权限

| Skill | 安装 | 需要什么 | 权限/边界 |
|---|---|---|---|
| 手写 | 复制 `skills/handwriting-digitizer` 或 `dist/handwriting-digitizer.zip` 到 `%USERPROFILE%\.qoder-cn\skills\` | Python、LM Studio 视觉模型；GLM key 可选 | 读 PDF、写工作区；云端模式会把页面图发到 GLM |
| 记忆 | 同上 | 任意能读写文件的 Agent；无网络 | 只移动不删除；不碰模板/索引/`.obsidian` |
| B 站 | 同上 | Python 3.12、yt-dlp、本地 ASR 模型 | 访问 B 站；登录视频需自备 Cookie，仓库不含凭据 |

## 复现与验收

- 手写：`docs/reproducibility.md`（步骤 + 验收数字 + 校准回归）
- 记忆：`demos/memory-demo.md`（示例库与预期归档表）
- B 站：`demos/bilibili-demo.md`（字幕优先、无字幕走本地 ASR、Cookie 说明）
- 隐私：`docs/privacy-scan.md`（第三方姓名、房号、缩写、机器路径已移除或打码；无密钥/Cookie）

## 反馈

试用后欢迎提：触发词是否好记、安装是否卡住、你最想加的下一个 Skill。Issue 或群里直接说都行。
