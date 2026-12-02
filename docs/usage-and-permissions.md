# 使用入口与配置/权限说明

## 1. handwriting-digitizer

**入口**：安装后 `/handwriting-digitizer`；或直接运行 `skills/handwriting-digitizer/scripts/init_workspace.py` 建工作区。

**依赖**

- Python ≥3.10、`uv`（或 pip）；`pymupdf` / `pillow` / `rapidfuzz`。
- LM Studio + 视觉模型：测试用 `Qwen3-VL-8B-Instruct`（GGUF Q6_K + mmproj F16，约 7.9 GB）。16 GB 显存可跑；CPU 会慢很多。
- LM Studio 设置：`chat.imageInputs.userMaxImageDimensionPixels` 设为 `4096`（默认 2048 会降采样，数字精度明显下降）。
- 可选：GLM API key（`glm-4.6v` 第二引擎；`glm-ocr` 版面接口需要按量余额）。写入工作区 `.env`：
  ```
  GLM_API_KEY=
  GLM_BASE_URL=https://open.bigmodel.cn/api/paas/v4
  LMSTUDIO_BASE=http://localhost:1234/v1
  ```

**权限**

- 读取输入 PDF；写入工作区（`work/`、`profile/`、`calibration/`）。
- 本地模型服务网络：`localhost:1234`。
- 若启用 GLM：访问 `open.bigmodel.cn`；笔记图像会发送到云端，敏感笔记建议只用本地引擎（`--no-glm`）。

**成本/速度参考**

- 本地：约 15–25 秒/页（8B，16 GB GPU），无边际成本。
- GLM：约 30–60 秒/页，千页级通常几元人民币。

**模型/许可证**

- Qwen3-VL-8B-Instruct：按其模型许可证使用。
- GLM-OCR（可选）：代码 Apache-2.0，模型 MIT（详见官方仓库）。

## 2. personal-memory-protocol

**入口**：安装后 `/personal-memory-protocol`；或把 `assets/portable-prompt.md` 交给任意文件读写 Agent。

**依赖**：无。目标是本地 Markdown 文件夹（Obsidian 库或普通目录），不需要联网、不需要特定模型。

**权限**

- 读写库目录；协议只移动文件、不删除，重名加后缀。
- 不触碰 `_assets/`、`00-模板/`、`.obsidian/`、`.git/`。
- 建议先备份/用 Git 管理库，再批量整理。

**体验**

- `demos/memory-sample-vault` 是三篇假笔记的最小示例库，可直接复制试跑。

## 3. bilibili-video-notes

**入口**：安装后 `/bilibili-video-notes`；或按 `demos/bilibili-demo.md` 直接运行脚本。

**依赖**

- Windows / macOS / Linux，Python 3.12 专用 venv；`requirements.txt` 含 yt-dlp、imageio-ffmpeg 等。
- 本地 ASR 二选一：
  - Qwen3-ASR（推荐）：SpeakMore 提供的 0.6B GGUF + `transcribe-cpp` 运行时，Node.js 22+；或自行下载 1.7B Q8_0 GGUF。
  - Foundry Local Whisper-small：`foundry-local-sdk` + 本地模型目录。
- 字幕优先；没有字幕才下载音频。

**权限**

- 网络：访问 B 站（元数据/字幕/音频）。频控 412/-799 时放慢或提供 Cookie。
- 登录可见视频：需要用户自己生成的 Netscape Cookie 文件（`--cookies`）。仓库与 Skill 不保存任何 Cookie、账号或 Token。
- 文件：写 `work/<BVID>/`（meta、字幕、音频、转写、笔记）。

**注意**

- 仅用于个人学习与已获授权的内容；遵守 B 站条款与版权要求。
- 不要把 Cookie 写进日志或提交到仓库。
