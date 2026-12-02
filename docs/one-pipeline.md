# 一条主线：从「写过 / 看过」到结构化个人知识库

三个 Skill 不是三件孤立工具，而是一条流水线的三段：

```mermaid
flowchart LR
  A[手写 PDF / 扫描 / 平板导出] --> B[handwriting-digitizer<br/>渲染 → 双引擎识别 → 对账校对]
  V[B 站视频 / 本地音频] --> W[bilibili-video-notes<br/>字幕优先 → 本地 ASR → 转写]
  B --> M[统一中间态<br/>Markdown + 来源锚点 + frontmatter]
  W --> M
  M --> P[personal-memory-protocol<br/>判类 / 标题 / 话题 / 索引]
  P --> K[(结构化个人知识库)]
  K -.校对与校准反馈.-> B
```

## 三层逻辑

1. **输入层**：手写与视频看起来是两种介质，进入系统后都先变成「可核对的一手文本」——手写走双引擎对账与人工校对，视频走字幕优先/本地 ASR，并保留来源与时间锚点。
2. **归档层**：统一中间态 Markdown 交给个人记忆协议，按事件/观点/知识/记录判类，补齐 frontmatter、话题与关联，更新 MOC/首页/统计，形成可检索、可交接的知识库。
3. **反馈层**：手写笔记的校对会沉淀为书写者画像与后处理规则；校准表作为回归测试。知识库越用越厚，识别越用越准。

## 一键入口

`integrations/kb-intake/intake.py` 把「输入 → 中间态 → 知识库收件箱」串成一条命令：

```bash
python integrations/kb-intake/intake.py \
  --vault ~/my-vault \
  --hd-workspace ~/notes-ws \
  --pdf ~/inbox/实验记录.pdf --pages 1-3 \
  --bvid BV1xxxxxxxxx
```

- 手写 PDF：在 `--hd-workspace` 中渲染并本地识别（存在转录时跳过），可加 `--with-glm` 生成对账 draft；每页产出一篇带 frontmatter 的 Markdown 写入知识库 `00-收件箱/`。
- 视频：优先字幕；无字幕走本地 ASR（Qwen3-ASR 或 Whisper），得到转写后写入收件箱；也可用 `--transcript-file` 直接导入已有转写。
- 收件箱落地后，对 Agent 说「整理一下」，或交给 `personal-memory-protocol` 的 portable prompt，完成判类、话题、索引与汇报。

## 数据契约（写入收件箱的 Markdown）

```yaml
---
title: 手写实验记录 p001        # 6–16 字，协议会再优化
type: 知识                      # 事件 | 观点 | 知识 | 记录
created: 2026-12-02
updated: 2026-12-02
tags: [话题/手写, 话题/来源/扫描, 话题/实验记录]
source: file:///.../实验记录.pdf#page=1
aliases: []
---
```

正文保留识别稿与「【待确认】」标记；校对在 handwriting 工作区完成后再回流，避免把错误直接固化进知识库。

## 边界

- 手写识别仍需人工校对；一键指的是「串联」，不是「免校对」。
- 视频转写受字幕/ASR 质量影响；登录可见内容需自备 Cookie，注意版权与平台条款。
- 知识库归档只移动不删除；批量操作前建议 Git/备份。
