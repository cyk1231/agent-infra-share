# 自进化手写电子化 Demo

## 场景

两份真实手写材料：55 页纸面扫描（行书、涂改、页边批注）+ 30 页平板矢量导出（公式、示意图、彩色标题），转成可校对的 Markdown，并通过校对不断校准识别。

## 视频

`demos/handwriting-digitizer-demo.mp4`（3:30，1080p）。章节：片头 → 流水线 → 本地识别 → 双引擎对账 → 校对回流 → 校准闭环 → 规模与交付。

## 最短体验路径

```bash
python skills/handwriting-digitizer/scripts/init_workspace.py ~/notes-ws
cd ~/notes-ws
uv venv .venv && uv pip install -p .venv/Scripts/python.exe -r requirements.txt

# 前置：LM Studio 加载 qwen3-vl-8b-instruct；图片上限 4096
python -m pipeline.ingest inbox/一页手写.pdf
python -m pipeline.batch --start 1 --limit 1 --no-glm
```

打开 `work/drafts/<页>.md`：有本地转录与图区占位；若启用 GLM，会额外出现 `【待确认：本地 X / GLM Y】` 对账标记。

## 校对与回流

1. 对照 `work/pages/<页>.png`，修正标记行，删除 `【待确认】`。
2. 运行 `python -m pipeline.review work/drafts/<页>.md`。
3. 查看 `profile/handwriting_rules.md`、`profile/postprocess.json`：新的书写特征与安全正则已生效，下一轮识别自动使用。

## 校准回归

```bash
python -m pipeline.calib_sheet    # 生成 calibration/校准表.html + labels.json
# 打印或在平板上填写（不要描摹印刷字，写在右侧空白格）
python -m pipeline.calib_eval     # 按行裁切笔迹、OCR、对照 labels 打分
```

本项目同口径结果：46 项，两次书写取较好；原始全对 28 / 失败 10，加后处理 33 / 6；自由连笔段落 CER 1.9%。数字形态 8/8 全对；`~/` 斜杠被读成数字 1 是最稳定的系统性错法，已用规则固化。

## 验收数字

- 85 页批处理：本地转录 85、GLM 对账 85、draft 85、图区 47 页、待确认标记 89 处。
- 第 1 页初稿 vs 人工校对 CER 3.68%；样品编号 0/7 → 7/7。
- 详细复现见 `docs/reproducibility.md`。
