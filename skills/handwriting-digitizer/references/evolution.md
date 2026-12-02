# Evolution Loop Reference

The system improves through corrections, without retraining until enough data exists.

## 1. Review a page

Edit `work/drafts/<stem>.md`:

1. Open the page image `work/pages/<stem>.png` side by side.
2. Resolve every `【待确认：…】` line against the image; fix the text and delete the marker.
3. Optionally skim the rest; fix typos, but keep numbers/units/IDs/formulas literal.

Do not edit `work/books/*.draft.md` (read-only view).

## 2. Capture corrections

```bash
python -m pipeline.review work/drafts/<stem>.md [more.md ...]
```

This snapshots versions, diffs against the last snapshot, writes pairs to `profile/corrections.jsonl` (with CER vs snapshot), and automatically rebuilds the profile.

## 3. Profile assets (generated; extras are hand-edited)

| File | Role |
|---|---|
| `profile/handwriting_rules.md` | injected into every recognition prompt |
| `profile/char_ledger.md` | labeled ledger: recognized → correct, type, context |
| `profile/glossary.json` | IDs / English tokens seen in corrections |
| `profile/postprocess.json` | deterministic regex fixes applied to every transcript |
| `profile/rules_extra.md` | **manual** user-specific prompt rules (never overwritten) |
| `profile/postprocess_extra.json` | **manual** user-specific regex rules (merged each rebuild) |

Rules of thumb:

- Put observations that help a model ("the `~/` slash looks like a vertical stroke", "≈ looks like x") in `rules_extra.md`.
- Put safe, context-anchored replacements in `postprocess_extra.json` (e.g. `CaAs→GaAs`, `健合机→键合机`, ID-prefix normalization).
- Only add a regex when it cannot corrupt legitimate text; prefer context anchors (`(?<=…)`, lookaheads).
- Never edit `handwriting_rules.md` / `postprocess.json` directly — they are regenerated.

## 4. Calibration sheet (ground truth, reusable)

Generate a sheet of ambiguous items mined from disagreements and `[?]` marks:

```bash
python -m pipeline.calib_sheet     # -> calibration/校准表.html + labels.json
```

Customize `SECTIONS` in `pipeline/calib_sheet.py` using the project's actual confusions (parse `【待确认】` lines and `[?]` contexts across drafts). Print it or open the PDF on a tablet; the user writes each item once or twice at normal speed in the blank cells (never tracing the printed target).

Score a filled vector PDF (tablet export works best; scans also supported):

```bash
python -m pipeline.calib_eval      # crops ink per row, OCRs, compares with labels
```

- Ink rows are matched to printed row numbers; crops are binarized to remove dashed borders.
- Scoring is best-of-two repetitions, normalized (whitespace, NFKC, `−`, `^`, `{}`), with exact-substring or CER.
- Outputs: `calibration/results/results.json`, `ocr_raw.jsonl`; a report can be derived by grouping categories.

Use the same sheet as a **regression test** after changing prompts, models, or rules. Typical findings: digits/units are fine; systematic errors concentrate in ID prefixes, symbols, and dense layouts.

## 5. When to fine-tune

Wait until corrections reach a few hundred page-level pairs. Candidate bases: GLM-OCR (LLaMA-Factory, official tutorial) or Qwen3-VL-8B (ms-swift LoRA on 16 GB). Feed `(page image, corrected draft)` pairs; keep the review loop running after fine-tuning.

## Escalation ladder

1. Prompt rule (cheap, immediate) → 2. Deterministic postfix (guaranteed for known patterns) → 3. Calibration-driven rule review → 4. LoRA fine-tune (last resort).