# 个人记忆整理协议 Demo

## 场景

一个 Obsidian/Markdown 笔记库，收件箱里堆着事件、观点、知识、备忘。协议让任意能读写文件的 Agent 按同一套规则完成：判类、起标题、归目录、补 frontmatter、打话题、加关联、更新索引，并输出可回滚的汇报。

## 5 分钟体验

```bash
cp -r demos/memory-sample-vault ~/memory-demo
cd ~/memory-demo
```

对 Agent 说「整理一下」，或把 `skills/personal-memory-protocol/assets/portable-prompt.md` 交给其他模型。示例库含三篇虚构笔记：

- `周三组会.md` → 事件 → `10-日志/YYYY-MM/`
- `rsync备份.md` → 知识 → `30-知识/`
- `工具应该适应人.md` → 观点 → `20-想法/`

## 预期结果

- 三篇文件被移动（非复制、非删除），`00-收件箱` 清空。
- frontmatter 含 `title/aliases/type/created/updated/tags`；每篇 1–3 个 `话题/…`。
- `00-索引` 的 MOC、首页、统计、话题表同步更新。
- 输出表格：原文件 | type | 新路径 | 话题；附回滚路径。

## 规则要点

- 只调结构，不改写、不翻译、不扩写。
- 不删除任何文件；不确定的留在收件箱并列为待确认。
- 不碰 `_assets/`、`00-模板/`、`.obsidian/`、`.git/`。
- 换模型/客户端不变：协议是 Markdown 规则，不是某个产品的配置。

## 验收

见 `docs/reproducibility.md` 的「personal-memory-protocol」小节。
