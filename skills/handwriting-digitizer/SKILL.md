---
name: handwriting-digitizer
description: Digitize handwritten notes (scanned paper or tablet-exported PDFs) into reviewed Markdown with a self-improving loop — dual-engine transcription (local vision model + GLM), numeric/ID reconciliation drafts, handwriting-profile prompt injection, deterministic postfix rules, and a calibration sheet used as a regression test. Use when converting handwritten PDFs/images to Markdown, building or applying a personal handwriting profile, or measuring and improving handwriting OCR accuracy.
---

# Handwriting Digitizer

## Overview

Convert handwritten PDFs into a faithful review draft plus a structured note, and keep improving accuracy for one specific writer: every human correction becomes prompt rules and safe postfix patterns; a filled calibration sheet provides a reusable benchmark. No fine-tuning is required to start.

## When to use

- Scanned notebook pages or tablet note exports (Flexcil, GoodNotes) → Markdown.
- Dense numeric notes (lab records, measurements) where numbers, units and sample IDs must be verified, not guessed.
- You want OCR quality to compound across pages for the same handwriting.

## Prerequisites

- Python ≥3.10 with `uv`.
- LM Studio serving a vision model — tested `qwen3-vl-8b-instruct` (GGUF Q6_K + mmproj, 16 GB GPU). Set LM Studio `imageInputs.userMaxImageDimensionPixels` to 4096; the 2048 default silently downsamples 300-DPI pages.
- Optional GLM API key (bigmodel.cn): `glm-4.6v` as the second engine; `glm-ocr` layout endpoint needs pay-as-you-go balance. Without it, batch falls back to local-only.
- Setup details: `references/setup.md`.

## Quick start

```bash
# 1. Create a workspace (copies the pipeline package, dirs, env templates)
python <skill-root>/scripts/init_workspace.py E:\notes-ws
cd E:\notes-ws
uv venv .venv
uv pip install -p .venv/Scripts/python.exe -r requirements.txt

# 2. Put PDFs in inbox/, fill .env (GLM_API_KEY optional);
#    start LM Studio server and load the model (see references/setup.md)

# 3. Render pages -> dual transcripts -> reconciliation drafts (resumable)
python -m pipeline.ingest inbox/a.pdf inbox/b.pdf
python -m pipeline.batch

# 4. Optional: assemble a book-level draft with page anchors
python -m pipeline.assemble "<source stem>"

# 5. Review drafts, then capture the learning
python -m pipeline.review work/drafts/<stem>.md
```

## Reviewing drafts

- Open `work/drafts/<stem>.md` beside `work/pages/<stem>.png`.
- Lines ending with `【待确认：本地 X / GLM Y】` are engine disagreements on numbers/IDs. Resolve them against the image, fix the text, delete the marker.
- `> [参考] …` lists GLM-only numeric lines (possible local omissions). `> [旁注] …` marks margin notes.
- Edit only `work/drafts/`; `work/books/` is a read-only view.
- After editing run `python -m pipeline.review <draft…>`. It snapshots, extracts correction pairs, computes CER, and rebuilds the profile automatically.

## The improvement loop

`profile/handwriting_rules.md` (prompt rules) + `profile/postprocess.json` (regex fixes) are injected/applied on every transcription. `review` regenerates both from `profile/corrections.jsonl`.

- Hand-edited, never overwritten: `profile/rules_extra.md`, `profile/postprocess_extra.json`.
- Generated: `handwriting_rules.md`, `char_ledger.md` (recognized → correct ledger), `glossary.json`, `postprocess.json`.
- Add prompt rules for model hints (“the `~/` slash looks like a vertical stroke”, “≈ resembles x”).
- Add postfix rules only when context-anchored and safe (`CaAs→GaAs`, `健合机→键合机`, ID prefix normalization); never blanket-replace `x`, `≈`, `1`.
- Escalation ladder: prompt rule → deterministic postfix → calibration-driven rule review → LoRA fine-tune (after a few hundred page-level pairs).

## Calibration (reusable ground truth)

```bash
python -m pipeline.calib_sheet    # generate calibration/校准表.html + labels.json
# print, or write on the PDF with a tablet; never trace the printed targets
python -m pipeline.calib_eval     # crop ink per row, OCR, score per item
```

Customize the `SECTIONS` in `pipeline/calib_sheet.py` from this project's actual confusions (mine `【待确认】` lines and `[?]` contexts). The sheet stays valid as a regression test: rerun `calib_eval` after changing models, prompts, or rules. See `references/evolution.md` for scoring details.

## Non-negotiable transcription rules

- Numbers, units, formulas, sample IDs: literal; never convert or “correct”; unreadable → `[?]`, unreadable line → `<!-- unrecognized line -->`.
- Ignore printed templates and page numbers; keep margin notes as `> [旁注] …`.
- Figures: transcript emits `[[FIGURE: desc]]`; `pipeline.figures` crops them and attaches `![desc](../assets/…png)` plus an OCR caption.
- Crossed-out content omitted; caret insertions folded into place.

## Commands

| Command | Purpose |
|---|---|
| `python -m pipeline.ingest <pdf…>` | PDF → PNG + manifests; `--dpi`, `--pages` |
| `python -m pipeline.recognize <png>` | local VLM transcript; `--no-profile` for A/B |
| `python -m pipeline.glm_chat <png>` | GLM second transcript |
| `python -m pipeline.glm_ocr <png>` | GLM-OCR layout parsing (needs balance) |
| `python -m pipeline.figures <png>` | detect/crop figures + label OCR |
| `python -m pipeline.draft <a.md> <b.md>` | merged review draft with flags; `--figures` |
| `python -m pipeline.batch` | full loop, resume-safe; `--start`, `--limit`, `--no-glm` |
| `python -m pipeline.assemble <source>` | book draft with page anchors |
| `python -m pipeline.review <draft…>` | capture corrections + rebuild profile |
| `python -m pipeline.tidy <draft> --local` | structured note (second track) |
| `python -m pipeline.consensus <a.md> <b.md>` | numeric/line diff report |
| `python -m pipeline.score <ref> <hyp>` | CER / 1-NED |
| `python -m pipeline.calib_sheet` / `calib_eval` | generate / score calibration sheet |

## Resources

- `scripts/init_workspace.py` — bootstrap a workspace.
- `scripts/pipeline/` — all stages as a Python package.
- `references/setup.md` — models, endpoints, costs.
- `references/pipeline.md` — dataflow, flags, failure classes.
- `references/evolution.md` — correction loop, profile schema, calibration/regression.