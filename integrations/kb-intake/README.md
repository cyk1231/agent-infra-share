# kb-intake：一键把「写过 / 看过」送进知识库

把 `handwriting-digitizer`、`bilibili-video-notes` 的输出统一成带 frontmatter 与来源锚点的 Markdown，写入个人记忆库的 `00-收件箱/`，再由 `personal-memory-protocol` 完成归档。

## 用法

```bash
python integrations/kb-intake/intake.py \
  --vault ~/my-vault \
  --hd-workspace ~/notes-ws \
  --pdf ~/inbox/实验记录.pdf --pages 1-3 \
  --bvid BV1xxxxxxxxx
```

- 手写：`--hd-workspace` 指向已初始化的 handwriting 工作区；默认只跑本地识别，已有转录会跳过；`--with-glm` 额外生成对账 draft 并优先使用它。
- 视频：默认字幕优先、无字幕走本地 ASR；也可 `--transcript-file 已有转写.txt` 或 `--summary-file 已整理笔记.md` 直接导入。
- `--dry-run` 只打印计划，不调用模型、不写文件。
- 写入的是 `00-收件箱/`，之后让 Agent「整理一下」或使用 portable prompt 完成判类、话题与索引。

## 前置

- 手写工作区按 `skills/handwriting-digitizer/scripts/init_workspace.py` 初始化，LM Studio 已加载视觉模型。
- 视频链路需要 `skills/bilibili-video-notes` 的依赖与本地 ASR 模型；登录视频需自备 Cookie。
- 知识库建议用 Git 管理，批量整理前先提交一次。

## 数据契约

详见 `docs/one-pipeline.md`：`title/type/created/updated/tags/source/aliases`，正文保留识别稿与【待确认】标记，校对在 handwriting 工作区完成后回流。
